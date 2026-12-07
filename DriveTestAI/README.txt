Drive Test AI
==============

On Windows, double-click build_exe.bat. It writes dist\DriveTestAI.exe.
This computer is Linux, so the exe is built on your Windows PC.

1. Run DriveTestAI.exe.
2. Choose the folder where you keep the logs. Press "Create folders" if the
   names are not there yet.
3. Put the files in these folders:

   idle                  idle-mode log
   active                active-mode log
   L3\Data L3            data Layer 3
   L3\Voice L3           voice Layer 3, named {session}_A.txt and {session}_B.txt
                         (a zip of those text files is also read)
   Drop and failed call  the drop/fail workbook (.xlsx)
                         columns: Call Status, Session Id A, Session Id B

4. Press Run.

The tool writes, inside that same folder:

   output\DriveTest_Report.xlsx
   output\DriveTest_Summary.pptx
   output\DriveTest_Web.html

The root cause is written from the Layer 3 and RF evidence in those files.
Leave the API key empty for that. If you paste a key, a cloud model rewrites
the root cause and the solution from the same evidence. The key is saved only
in ai_config.json next to your logs.
