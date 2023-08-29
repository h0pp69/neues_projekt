# imports
from lib.TIA import TiaHardwareGeneral as hwGeneral
from lib.DialogManager import FileQuestion, ListQuestion, dialog_manager
import os
from System.Collections.Generic import List
from System.IO import FileInfo
import Siemens.Engineering as tia

EXPORT_PATH = "_Config"
class MfsMinusConfig:

    def __init__(self) -> None:

        # export missing datablocks
        required_db = ["dbLeTypen", "dbLeTypenNamen", "dbPlatzparameter"]
        missing = [d for d in required_db if not os.path.exists(os.path.join(EXPORT_PATH, f"{d}.db"))]
        self.export_missing(missing)

        # 


    def export_missing(self, missing):
        if len(missing) > 0: 
            
            # get project
            tiaPath = FileQuestion(question="Bitte vollständigen Pfad zum TIA-Projekt angeben",
                                   dialog_manager=dialog_manager,
                                   helptext="zum Beispiel: C:\Daten\TIA\V15\XXX-RBG\XXX-RBG.ap15_1\nTipp: Rechtsklick auf Projekt (ganz oben) im TIA-Projektbaum. Im Punkt Eigenschaften ist dann der Speicherort angegeben").ask()
            

            tiaProject = hwGeneral.connectTIAProject(tiaPath)

            # select plc
            devices = hwGeneral.collectDevices(tiaProject)
            plcSelect = ListQuestion(question="Bitte CPU auswählen", 
                                     answers=[c.name for c in devices if c.is_cpu], 
                                     dialog_manager=dialog_manager).ask()
            
            plc = devices[plcSelect]

            # export missing
            for block_name in missing:
                self.export_tia_block(plc, block_name, os.path.join(EXPORT_PATH, f"{block_name}.db"))

    def export_tia_block(self, cpu, block_name, save_path):

        software = cpu.software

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
        software.ExternalSourceGroup.GenerateSource(blockList, FileInfo(os.path.abspath(save_path)), tia.SW.ExternalSources.GenerateOptions(0))

CONFIG = MfsMinusConfig()
