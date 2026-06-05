from PySide import QtGui,QtCore 
import FreeCAD, FreeCADGui

import glob 
import re
import time
import pathlib
import sys


import os
__dir__ = os.path.dirname(__file__)


def clearReport():
    mw=FreeCADGui.getMainWindow()
    r=mw.findChild(QtGui.QTextEdit, "Report view")
    r.clear()
  
def isValid(file):
    if not os.path.isfile(file):
        return False
    if file == __file__:
        return False
    head, tail = os.path.split(file) 
    if tail == "__init__.py":
        return False
    if not "." in tail:
        return False        
    ext = tail.split(".")[-1]
    if not ext in ["py", "FCMacro"]:
        return False
    pattern = r"(19\d\d|20\d\d)_(0[1-9]|1[0-2])_(0[1-9]|[12]\d|3[01])"
    if re.match(pattern, tail):
        return False
    return True
    
def getMacroDir():
    grp = App.ParamGet("User parameter:BaseApp/Preferences/Macro")
    return grp.GetString("MacroPath")
    
def getMacros():
    macroDir = getMacroDir()
    files = SubFiles(macroDir).getFilelist()
    filenames = []
    root_split_len = len(backslash2slash(macroDir).split("/"))
    for i1, file in enumerate(reversed(files)):
        head, tail = os.path.split(file) 
        folder = head.split("/")
        if len(folder) > root_split_len:
            folder = "/".join(folder[root_split_len:])
        else:
            folder = ""
        strtime = time.strftime('%d.%m.%Y', time.localtime(os.path.getmtime(file)))
        valid = isValid(file)
        if isValid(file):
            filenames.append([tail, strtime, folder])
    return macroDir, filenames
    
def backslash2slash(string):
    raw_string = r'{}'.format(string)
    return raw_string.replace("\\", "/")
    
def runIt(arPath):
    file = backslash2slash(os.path.join(*arPath))
    norm_path = os.path.normpath(file)
    run_macro_file(file)    

def run_macro_file(fp_macro, use_local_env=None):
    # https://forum.freecad.org/viewtopic.php?p=891588#p891588
    if use_local_env is None:
        grp = App.ParamGet("User parameter:BaseApp/Preferences/Macro")
        use_local_env = grp.GetBool("LocalEnvironment")

    glob = sys.modules['__main__'].__dict__  # in most cases this is the same as "glob = globals()"
    
    if use_local_env:
        glob = glob.copy()
    
    with open(fp_macro, 'rb') as fd:
        source = fd.read()
    
    code = compile(source, fp_macro, 'exec')
    exec(code, glob, glob)

    
class SubFiles():
    def __init__(self, root_dir):
        self.root_dir = root_dir
        self.fileTypes = ["py", "FCMacro"]

    def isValid(self, file):
        if not os.path.isfile(file):
            return False
        head, tail = os.path.split(file) 
        if not "." in tail:
            return False        
        ext = tail.split(".")[1]
        if not ext in self.fileTypes:
            return False
        return True

    def getFilelist(self):
        files = [filename.replace("\\", "/") for filename in glob.iglob(self.root_dir + '**/**', recursive=True) if self.isValid(filename)]
        return files
    
class MacroLauncherWidget(QtGui.QMainWindow):
    def __init__(self, dockname):  
        super(MacroLauncherWidget, self).__init__()
        self.folder, self.filenames = getMacros()
        self.settings = QtCore.QSettings('MacroLauncher', 'MacroLauncherWidget')
        layout = QtGui.QWidget()
        layout.setLayout(self.__UI_Layout__("Layout"))
        self.setCentralWidget(layout) 

    def __UI_Layout__(self, key):
        vbox = QtGui.QVBoxLayout()
        vbox.addLayout(self.__UI_Folder__())
        vbox.addLayout(self.__UI_Search__())
        vbox.addLayout(self.__UI_Table__())
        vbox.addLayout(self.__UI_Buttons__())
        return vbox        
        
    def __UI_Folder__(self):
        hbox = QtGui.QHBoxLayout()
        self.leFolder = QtGui.QLineEdit()
        self.leFolder.setText(self.folder)
        hbox.addWidget(self.leFolder)
        return hbox
        
    def __UI_Search__(self):
        searchText = self.settings.value('searchText', "")
        hbox = QtGui.QHBoxLayout()
        hbox.addStretch()
        hbox.addWidget(QtGui.QLabel("Search:"))
        self.leSearch = QtGui.QLineEdit()
        self.leSearch.setText(searchText)
        self.leSearch.editingFinished.connect(self.onSearch)
        hbox.addWidget(self.leSearch)
        btn = QtGui.QPushButton('Search', self)
        btn.clicked.connect(self.onSearch)
        btn.setAutoDefault(False)
        hbox.addWidget(btn)
        btn = QtGui.QPushButton('Reset', self)
        btn.clicked.connect(self.onReset)
        btn.setAutoDefault(False)
        hbox.addWidget(btn)
        return hbox
        
    def onSearch(self):
        text = self.leSearch.text().lower()
        self.settings.setValue('searchText', text)
        for row in range(self.tablewidget.rowCount()):
            item = self.tablewidget.item(row, 0)
            self.tablewidget.setRowHidden(row, text not in item.text().lower())
            
    def onReset(self):
        self.leSearch.setText("")
        self.settings.setValue('searchText', "")
        for row in range(self.tablewidget.rowCount()):
            item = self.tablewidget.item(row, 0)
            self.tablewidget.setRowHidden(row, False)
        
    def __UI_Table__(self):
        hbox = QtGui.QHBoxLayout()
        colcnt = len(self.filenames[0])
        rowcnt = len(self.filenames)        
        self.tablewidget = QtGui.QTableWidget(rowcnt, colcnt)
        header = QtGui.QHeaderView(QtCore.Qt.Orientation.Horizontal)
        header.setResizeMode(QtGui.QHeaderView.ResizeToContents)
        header.setStretchLastSection(True)
        header.setDefaultAlignment(QtCore.Qt.AlignmentFlag.AlignLeft)
        header.setSectionsClickable(True)
        self.tablewidget.setHorizontalHeader(header)
        self.tablewidget.setHorizontalHeaderLabels(["File", "Last Upd", "Subfolder"])
        self.tablewidget.verticalHeader().hide()
        for row in range(rowcnt):
            for col in range(colcnt):
                item = QtGui.QTableWidgetItem(str(self.filenames[row][col]))
                self.tablewidget.setItem(row, col, item)
        self.tablewidget.setSortingEnabled(True)
        self.tablewidget.sortItems(0)
        hbox.addWidget(self.tablewidget)
        return hbox
        
    def __UI_Buttons__(self):
        hbox = QtGui.QHBoxLayout()
        btn = QtGui.QPushButton('Run', self)
        btn.clicked.connect(self.onRun)
        btn.setAutoDefault(False)
        hbox.addWidget(btn)
        return hbox 
            
    def onRun(self):
        #arPath = [FreeCAD.getUserMacroDir()]
        arPath = [getMacroDir()]
        row = self.tablewidget.currentRow()
        if self.tablewidget.item(row, 2):
            arPath.append(self.tablewidget.item(row, 2).text())
        if self.tablewidget.item(row, 0):
            arPath.append(self.tablewidget.item(row, 0).text())
        else:
            FreeCAD.Console.PrintWarning("no macro selected" + "\n")
            return
        runIt(arPath)
    
class MacroLauncherDockWidget(QtGui.QDockWidget):

    def __init__(self):
        super(MacroLauncherDockWidget, self).__init__()
        mw=FreeCADGui.getMainWindow()
        mw.addDockWidget(QtCore.Qt.RightDockWidgetArea, self)
        self.setWindowTitle("MacroLauncher")
        self.setObjectName("MacroLauncherDock")
        self.setAttribute(QtCore.Qt.WA_DeleteOnClose, True)
        self.dockedWidget = MacroLauncherWidget("MacroLauncherDock")
        self.setWidget(self.dockedWidget)
        
    def getUIWidget(self):
        return self.dockedWidget
        
    def closeEvent(self, ev):
        print("MacroLauncher MacroLauncherDockWidget closeEvent")
        
        
clearReport()
mw = FreeCADGui.getMainWindow()
dw = mw.findChild(QtGui.QWidget, "MacroLauncherDock")
if dw == None:    
    dw = MacroLauncherDockWidget()
else:        
    dw.show()
FreeCAD.Gui.updateGui()
