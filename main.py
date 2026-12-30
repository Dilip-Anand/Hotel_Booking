import os
from datetime import date

import psycopg
from psycopg.rows import dict_row
from fastapi import FastAPI

import secrets
from fastapi import Header, HTTPException
from pydantic import BaseModel, Field
from fastapi.middleware.cors import CORSMiddleware

OWNER_KEY = os.environ["OWNER_KEY"]

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-API-Key"],
)
DB_URL = os.environ["DATABASE_URL"]

@app.get("/availability")
def availability(day: date, stay_type: str):
    sql = """
        Select * from(
SELECT
    a.staydate AS DateAvl,
    s.stay_type_name AS Stype,
    s.stay_description,
    a.available AS available
FROM staytype s
JOIN availability a
    ON s.stay_type_id = a.stay_type_id
)
where DateAvl = %s AND Stype = %s;

    """
    with psycopg.connect(DB_URL, row_factory=dict_row) as conn:
        row = conn.execute(sql, (day,stay_type)).fetchone() 

    if row is None:
        raise HTTPException(404, "No availability data for this date and stay type")

    if row["available"] == 0:
        row["message"] = "No units available"
    else:
        row["message"] = f"{row['available']} unit(s) available"

    return row
class BookingIn(BaseModel):
    name: str
    phone: str
    stay_date: date
    stay_type_name: str
    no_of_units: int = Field(gt=0)
    no_of_persons: int = Field(gt=0)
    mail: str
    address: str
    idtype: str
    idno: str 

@app.post("/bookings", status_code=201)
def create_booking(b: BookingIn, x_api_key: str = Header()):
    if not secrets.compare_digest(x_api_key.encode(), OWNER_KEY.encode()):
        raise HTTPException(401, "Wrong key")
    try:
        with psycopg.connect(DB_URL) as conn:
            row = conn.execute(
                "SELECT stay_type_id FROM staytype WHERE stay_type_name = %s",
                (b.stay_type_name,)).fetchone()
            if row is None:
                raise HTTPException(404, "Unknown stay type")
            stay_type_id = row[0]

            price = conn.execute(
                "SELECT min(base_price) FROM unit WHERE stay_type_id = %s",
                (stay_type_id,)).fetchone()[0]
            if price is None:
                raise HTTPException(404, "Unknown stay type")
            
            customer_id = conn.execute(
                "INSERT INTO customer (custname, custphn, custmail) VALUES (%s, %s, %s) "
                "RETURNING customerid", (b.name, b.phone, b.mail)).fetchone()[0]
            
            booking_id = conn.execute(
                "INSERT INTO booking (customerid, staydate, stay_type_id, members, price, no_of_units) "
                "VALUES (%s, %s, %s, %s, %s, %s) RETURNING bookingid",
                (customer_id, b.stay_date, stay_type_id,
                 b.no_of_persons, price * b.no_of_units, b.no_of_units)).fetchone()[0]
            
            address_id = conn.execute(
                "INSERT INTO customerinfo (customerid, address, idtype, idno)" 
                "values(%s,%s,%s,%s) RETURNING addressid",
                (customer_id, b.address,b.idtype,b.idno)).fetchone()[0]

            update_availability = conn.execute(
                "Update availability "
                "set booked = booked+ %s, available = available - %s "
                "where stay_type_id = %s AND staydate = %s "
                "AND available >= %s ",
                (b.no_of_units,b.no_of_units,stay_type_id,b.stay_date, b.no_of_units))
            if update_availability.rowcount == 0:
                raise HTTPException(409, "Not enough units for that date")
            
        return {"bookingid": booking_id}
           
    
    except psycopg.errors.CheckViolation:
        raise HTTPException(409, "Not enough units available")
    except psycopg.errors.RaiseException:
        raise HTTPException(409, "Date not open for booking")

@app.post("/bookings/{booking_id}/cancel")
def cancel_booking(booking_id: str, x_api_key: str = Header()):
    if not secrets.compare_digest(x_api_key.encode(), OWNER_KEY.encode()):
        raise HTTPException(401, "Wrong key")

    with psycopg.connect(DB_URL) as conn:
        row = conn.execute(
            "UPDATE booking SET status = 'cancelled' "
            "WHERE bookingid = %s AND status = 'confirmed' "
            "RETURNING staydate, stay_type_id, no_of_units",
            (booking_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "No active booking with this ID")

        staydate, stay_type_id, no_of_units = row
        conn.execute(
            "UPDATE availability "
            "SET booked = booked - %s, available = available + %s "
            "WHERE stay_type_id = %s AND staydate = %s",
            (no_of_units, no_of_units, stay_type_id, staydate))

    return {"booking_id": booking_id, "status": "cancelled"}

@app.get("/stays")
def stays():
    sql = """
        SELECT s.stay_type_name AS name,
               s.stay_description AS description,
               min(u.base_price) AS price
        FROM staytype s
        LEFT JOIN unit u ON u.stay_type_id = s.stay_type_id
        GROUP BY s.stay_type_id, s.stay_type_name, s.stay_description
        ORDER BY s.stay_type_id
    """
    with psycopg.connect(DB_URL, row_factory=dict_row) as conn:
        return conn.execute(sql).fetchall()
