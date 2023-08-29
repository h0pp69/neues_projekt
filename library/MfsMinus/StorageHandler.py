import sqlite3
from collections import namedtuple
from library.Config.Default import LOAD_UNITS
import json
import pandas as pd
import os
import numpy
import shutil

class LoadUnit:
    
    def __init__(self, number=None,actual_position=None,type=None,destination=None,handling_device=None,status=None,) -> None:
        self.number = number
        self.actual_position = actual_position
        self.type = type
        self.destination = destination
        self.handling_device = handling_device
        self.status = status

class StoragePlace:
    
    def __init__(self, name = None, occupation = None, height = None, width = None, length = None, lhd = None, block_cause = None) -> None:
        self.name = name
        self.occupation = occupation
        self.height = height
        self.width = width
        self.length = length
        self.lhd = lhd
        self.block_cause = block_cause

    def fits_size(self, length, width, height, lhd):
        return self.length >= length  and self.width >= width and self.height >= height and f"|{lhd}|" in self.lhd
 
class StorageHandler:
    
    def __init__(self, db_file) -> None:
        self.db_file = db_file
        self.storage_places_from_excel()


    @property
    def cursor(self):
        connection = sqlite3.connect(self.db_file)
        return connection.cursor()

    def fetch_le(self, le_nr):
        le = self.cursor.execute(f"SELECT * FROM load_units WHERE number ='{le_nr}'").fetchone()
        if le is not None: return LoadUnit(*le)
            
    def update_le(self, data):
        
        # prepare
        update_string = ', '.join([f'"{k}"="{v}"' for k, v in data.__dict__.items() if v is not None and v != ''])
        cursor = self.cursor
        
        # update entry
        cursor.execute(f'UPDATE load_units SET {update_string} WHERE "number"="{data.number}"')
        cursor.connection.commit()

    def create_le(self, load_unit:LoadUnit):
        
        # statement values
        keys, values = [], []
        for k, v in load_unit.__dict__.items():
            if v is not None and v != '':
                keys.append(f'"{k}"')
                values.append(f'"{v}"')

        # create statement
        statement = f'INSERT INTO load_units ({", ".join(keys)}) VALUES ({", ".join(values)})'
        
        # execute
        cursor = self.cursor
        cursor.execute(statement)
        cursor.connection.commit()
    
    def next_orders(self):
        
        # update orders
        for el in self.cursor.execute(f"SELECT * FROM load_units WHERE destination = 'rack'").fetchall():
            
            # define load unit
            lu = LoadUnit(*el)

            # update load unit
            updated = LoadUnit(number=lu.number, type=lu.type)
            if not lu.type in LOAD_UNITS: 
                updated.status="Load unit type not defined"
            else:
                self.find_storage(updated)
            
            # update database
            self.update_le(updated)
            
        
        # additional query
        and_query = "AND destination <> 'rack'"

        # get active orders
        orders = [LoadUnit(*e) for e in self.cursor.execute(f"SELECT * FROM load_units WHERE status ='drop' {and_query}").fetchall()]
        if len(orders) > 0: return orders
        
        # get active orders
        orders = [LoadUnit(*e) for e in self.cursor.execute(f"SELECT * FROM load_units WHERE status ='pickup' {and_query}").fetchall()]
        if len(orders) > 0: return orders

        # destination not reached
        return [LoadUnit(*e) for e in self.cursor.execute(f"SELECT * FROM load_units WHERE actual_position <> destination {and_query}").fetchall()]
        

    def find_storage(self, load_unit:LoadUnit):
        
        # load unit size
        if not load_unit.type in LOAD_UNITS: 
            load_unit.status = "FindStorage: Type not defined in list"
            return 
        size = LOAD_UNITS[load_unit.type]

        # load unit already booked
        db_item = self.cursor.execute(f"SELECT * FROM storage_places WHERE occupation ='{load_unit.number}'").fetchone()
        if db_item is not None:
            place = StoragePlace(*db_item)

            # place fits
            if place.fits_size(**size) and place.block_cause == "": 
                load_unit.destination = place.name
                load_unit.status = "FindStorage: destination already reserved"
                return
            
            # place is too small
            place.occupation = ""
            self.update_place(place)
                    
        # find new
        size_query = lambda operator: f"width {operator} {size['width']} AND height {operator} {size['height']} AND length {operator} {size['length']} AND lhd LIKE '%|{size['lhd']}|%'"
        
        db_item = self.cursor.execute(f"SELECT * FROM storage_places WHERE occupation = '' AND {size_query('=')}").fetchone()
        if db_item is None: db_item = self.cursor.execute(f"SELECT * FROM storage_places WHERE occupation = '' AND {size_query('>=')}").fetchone()
        if db_item is None:
            load_unit.status = "FindStorage: No free place found"
            return
        
        # update place
        new_place = StoragePlace(name=db_item[0], occupation=load_unit.number)
        self.update_place(new_place)

    def update_place(self, place):
        
        # prepare
        update_string = ', '.join([f'"{k}"={json.dumps(v)}' for k, v in place.__dict__.items() if v is not None])
        cursor = self.cursor
        
        # update entry
        cursor.execute(f'UPDATE storage_places SET {update_string} WHERE "name"="{place.name}"')
        cursor.connection.commit()

    def storage_places_from_excel(self):
        
        # check storage path
        storage_path = "_Config\RackUpdate.xlsx"
        finished_storage_path = "_Config\RackUpdate_done.xlsx"

        if not os.path.exists(storage_path): return

        # try to load file
        try:
            df = pd.read_excel(storage_path, engine="openpyxl", sheet_name="export", dtype={'name': str, 'occupation': str, 'height': 'int16', 'width': 'int16', 'length': 'int16', 'lhd': str})
        except: return

        # remove existing rows
        cursor = self.cursor
        cursor.execute("DELETE FROM storage_places")

        # create new
        for row in df.iloc:
            
            # create new obj
            keys, values = [], []
            for k, v in dict(row.dropna()).items():
                keys.append(f'"{k}"')
                if type(v) is numpy.int16: v = int(v)
                values.append(json.dumps(v))
                
            # add data
            cursor.execute(f"INSERT INTO storage_places ({','.join(keys)}) VALUES ({','.join(values)})")

        # finish
        cursor.connection.commit()
        shutil.move(storage_path, finished_storage_path)
            
        

            
