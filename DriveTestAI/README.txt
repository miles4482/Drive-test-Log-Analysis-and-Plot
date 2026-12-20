Drive Test AI
==============

Download DriveTestAI-v2.54.zip, unzip it, then double-click
DriveTestAI-Setup_v2.54.exe. It does not need a separate Python install.
A .rar file is opened with WinRAR or 7-Zip on this PC.
After setup, open Drive Test AI from the Start menu.

1. Select one folder named DriveTestReport. Press Refresh file lists if the
   task folders are not there yet. The tool creates any that are missing.

2. Put the files in these folders:

   Idle Mode Log File     idle .sqz, .csv, .xlsb, .xlsx, .xls, or an archive
   Active Mode Log File   active .sqz, .csv, .xlsb, .xlsx, .xls, or an archive
   Layer 3\Layer 3_Data   data Layer 3 as .txt, .xml, .csv, .log, or an archive
   Layer 3\Layer 3_voice  voice Layer 3 for calls, call failed, and CST
                          named {session}_A and {session}_B
                          .txt, .xml, .csv, .log, and archives are read
                          The tool checks both Layer 3 folders on every run.
   Call Drop and Failed   the drop/fail call list
                          .xlsx, .xlsb, .xls, .csv, or an archive
                          columns: Call Status, Session Id A, Session Id B
   CST                    the call setup time log
                          .xlsx, .xlsb, .xls, .csv, or an archive
   System Dump            the cell system dump
                          .xlsb, .xlsx, .xls, .csv, or an archive

   Every folder is read in these formats. A .rar, .zip, or .7z is opened and
   every file inside it is read. RAR uses WinRAR or 7-Zip on this PC.
   A .sqz log is listed. When the .sqz is not an archive, the samples are
   read from the csv or Excel export in the same folder.

   A folder you add later is shown as Later task. The tool keeps that folder
   and reads the files in it, including archives.

3. Press Generate Report.

The tool writes, inside DriveTestReport\output:

   DriveTest_Report.xlsx
   DriveTest_Summary.pptx
   DriveTest_Web.html

The root cause is written from the Layer 3 and RF evidence in those files.
Leave the API key empty for that. If you paste a key, a cloud model rewrites
the root cause and the solution from the same evidence. The key is saved only
in ai_config.json next to your logs.
