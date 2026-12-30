CREATE TABLE staytype(
stay_type_id INT PRIMARY KEY, 
stay_type_name TEXT NOT NULL UNIQUE,
stay_description TEXT
);

CREATE TABLE unit(
unit_id INT PRIMARY KEY,
stay_type_id INT REFERENCES staytype,
capacity INT NOT NULL CHECK (capacity >= 0),
base_price NUMERIC(10,2) NOT NULL CHECK (base_price >= 0)
);

Insert into customer(custname, custphn, custmail)
values('Dora',9568235251, 'dora@gmail.com')

CREATE TABLE customerinfo(
customerid text references customer,
addressid text GENERATED ALWAYS AS(customerid || '01') STORED PRIMARY KEY,
address text,
idtype text NOT NULL,
idno text NOT NULL
);

insert into customerinfo(customerid, address, idtype, idno)
values('29122026165946', 'Bangalore', 'PAN', 'ABCD0001');
bookingid text GENERATED ALWAYS AS(

CREATE TABLE booking(
customerid text references customer,
bookingid text PRIMARY KEY DEFAULT
to_char(now() AT TIME ZONE 'Asia/Kolkata', 'DDMMYYYYHH24MISS'),
staydate date not null,
stay_type_id INT REFERENCES staytype,
price NUMERIC(10,2) NOT NULL,
members int not null
);


insert into booking(customerid,staydate,stay_type_id, price,members)
values('29122026165946', '2026-12-29', '1001',1250.00,2);

CREATE TABLE availability (
  staydate date,
  stay_type_id int REFERENCES staytype,
  booked int NOT NULL CHECK (booked >= 0),
  available int NOT NULL CHECK (available >= 0),
  PRIMARY KEY (staydate, stay_type_id));

INSERT INTO availability(staydate,stay_type_id, booked,available)
SELECT d::date, u.stay_type_id, 0, u.quantity
FROM unit u
CROSS JOIN generate_series(current_date, current_date + 10,
                           interval '1 day') d
GROUP BY d, u.stay_type_id,u.quantity;

ALTER TABLE unit 
ADD column quantity int references staytype;

UPDATE unit u
SET quantity = s.quantity
FROM staytype s
WHERE u.stay_type_id = s.stay_type_id;