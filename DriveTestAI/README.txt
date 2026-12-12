Drive Test AI
==============

Download DriveTestAI-Setup.zip, unzip it, then double-click DriveTestAI-Setup.exe.
It does not need a separate Python install. After setup, open Drive Test AI
from the Start menu.

1. Choose the folder where you keep the logs. Press "Create folders" if the
   names are not there yet.
2. Put the files in these folders:

   idle                  idle-mode log
   active                active-mode log
   L3\Data L3            data Layer 3
   L3\Voice L3           voice Layer 3, named {session}_A.txt and {session}_B.txt
                         (a zip of those text files is also read)
   Drop and failed call  the drop/fail workbook (.xlsx)
                         columns: Call Status, Session Id A, Session Id B

3. Press Run.

The tool writes, inside that same folder:

   output\DriveTest_Report.xlsx
   output\DriveTest_Summary.pptx
   output\DriveTest_Web.html

The root cause is written from the Layer 3 and RF evidence in those files.
Leave the API key empty for that. If you paste a key, a cloud model rewrites
the root cause and the solution from the same evidence. The key is saved only
in ai_config.json next to your logs.
