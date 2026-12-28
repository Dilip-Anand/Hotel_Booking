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
