Drive Test AI
==============

Download DriveTestAI-Setup_v2.51.zip, unzip it, then double-click
DriveTestAI-Setup_v2.51.exe. It does not need a separate Python install.
After setup, open Drive Test AI from the Start menu.

1. Select one folder named DriveTestReport. Press Refresh file lists if the
   task folders are not there yet. The tool creates any that are missing.

2. Put the files in these folders:

   Idle Mode Log File     idle .sqz log, or the Excel export of that log
   Active Mode Log File   active .sqz log, the Excel export, or a .rar / .zip / .7z of that export
   Layer 3\Layer 3_Data   data Layer 3 messages
   Layer 3\Layer 3_voice  voice Layer 3 for calls, call failed, and CST
                          named {session}_A.txt and {session}_B.txt
                          (a zip of those text files is also read)
                          The tool checks both Layer 3 folders on every run.
   Call Drop and Failed   the drop/fail workbook (.xlsx)
                          columns: Call Status, Session Id A, Session Id B
   CST                    the call setup time workbook (.xlsx)
   System Dump            the cell system dump (System DUMP.xlsb or Excel)

   A .sqz log is listed. The samples are read from the Excel export in the
   same folder. A .rar, .zip, or .7z in Active Mode Log File is opened, and
   the Excel log inside it is read. The same archive open is used for the
   other workbook folders.

   A folder you add later is shown as Later task. The tool keeps that folder
   and reads the files in it.

3. Press Generate Report.

The tool writes, inside DriveTestReport\output:

   DriveTest_Report.xlsx
   DriveTest_Summary.pptx
   DriveTest_Web.html

The root cause is written from the Layer 3 and RF evidence in those files.
Leave the API key empty for that. If you paste a key, a cloud model rewrites
the root cause and the solution from the same evidence. The key is saved only
in ai_config.json next to your logs.
