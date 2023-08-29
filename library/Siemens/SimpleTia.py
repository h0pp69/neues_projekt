# IMPORTS ################################################################################################
import sys
import os
from time import sleep
import openpyxl as xls
import pandas as pd
import clr
import re
import numpy as np
from collections import namedtuple
from bs4 import BeautifulSoup as bs
from argparse import ArgumentParser

DEBUG_MODE = True
EXPORTS_PATH = "_exports"

# TIA PORTTAL ##############################################################################################

# system references
clr.AddReference('System.Collections')
from System.Collections.Generic import List
from System.IO import DirectoryInfo,FileInfo

class SimpleTiaPortal:

    def __init__(self, tia_project, cpu_name, force_download = not DEBUG_MODE, exports_path=EXPORTS_PATH) -> None:
        
        # store
        self.tia_project = tia_project
        self.cpu_name = cpu_name
        self.project_path = os.path.join(EXPORTS_PATH, self.tia_project.split(os.sep)[-2], self.cpu_name)

        self.force_download = force_download
        self.__registered = set()
        self.__register_dll()

    def get_db(self, block_name):
        save_path = os.path.join(self.project_path, block_name +".db")

        # start export
        must_download = self.force_download and not block_name in self.__registered
        self.__registered.add(block_name)
        
        # already downloaded
        if not os.path.exists(save_path) or must_download:
            try:
                self.export_tia_block(block_name, save_path)
            except:
                if os.path.exists(save_path): print("Export failed: Using existent data file")
                else:
                    print("TIA DATA EXPORT FAILED")
                    sleep(5)
                    exit()
        
        # get data
        with open(save_path) as f:
            return f.read()

    def export_tia_block(self, block_name, save_path):

        # depencies
        import Siemens.Engineering as tia
        import Siemens.Engineering.HW.Features as hwf
        
        # open project
        project = self.connectTIAProject()

        # get cpu
        cpuDevice = next((dev for dev in project.Devices if dev.Name == self.cpu_name), None)
        if cpuDevice is None: raise Exception("TIA CPU not found")

        # get software
        service = cpuDevice.DeviceItems[1].GetService[hwf.SoftwareContainer]()
        if service is None: raise Exception("No Software Container found")
        software = service.Software

        # define block finder
        def find_block(name, group):

            # block found
            block = next((b for b in group.Blocks if b.Name == name), None)
            if block is not None: return block

            # search in all groups
            blocks = [find_block(name, group) for group in group.Groups]
            block = next((b for b in blocks if b is not None), None)
            if block is not None: 
                return block
        
        # find block
        block = find_block(block_name, software.BlockGroup)
        blockList = List[tia.SW.Blocks.PlcBlock]()
        blockList.Add(block)

        # update filesystem
        folder = os.path.split(save_path)[0]
        if not os.path.exists(folder): os.makedirs(folder)
        if os.path.exists(save_path): os.remove(save_path)

        # export
        software.ExternalSourceGroup.GenerateSource(blockList, FileInfo(os.path.abspath(save_path)), 0)
    
    def __register_dll(self):

        # get version
        version = os.path.splitext(self.tia_project)[1][3:]

        # dll import    
        if version == '17':
            dllPath = r'C:\\Program Files\\Siemens\\Automation\\Portal V17\\PublicAPI\\V17\\Siemens.Engineering.dll'
        elif version == '15_1':
            dllPath = r'C:\\Program Files\\Siemens\\Automation\\Portal V15_1\\PublicAPI\\V15.1\\Siemens.Engineering.dll'
        elif version == '14':
            dllPath = r'C:\\Program Files\\siemens\\Automation\\Portal V14\\PublicAPI\\V14 SP1\\Siemens.Engineering.dll'
        else:
            dllPath = f'C:\\Program Files\\siemens\\Automation\\Portal V{version}\\PublicAPI\\V{version}\\Siemens.Engineering.dll'
        try:
            clr.AddReference(dllPath)
        except:
            print(f'TIA-Portal Version {version} nicht gefunden!')
            sleep(3)
            exit()

    # connect to opened project
    def connectTIAProject(self):
        # tia depencies
        import Siemens.Engineering as tia

        try:
            processes = tia.TiaPortal.GetProcesses()

            for process in processes:

                # no procect opened
                if process.ProjectPath is None: continue

                # path found
                if os.path.abspath(process.ProjectPath.FullName) == os.path.abspath(self.tia_project):
                    projects = list(process.Attach().get_Projects())
            
                    if len(projects) == 0:
                        print("No Projects found")
                    else:
                        return projects[0]

            input('Bitte Projekt (' + self.tia_project + ') öffnen und anschließend mit ENTER bestätigen')
            return self.connectTIAProject()

        except Exception as e:
            print(e)
            input('Fehler beim Verbinden zum Projekt (' + self.tia_project + ') aufgetreten')
            raise e
