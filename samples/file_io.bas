' file_io.bas — File I/O with Open, Close, Print #, Line Input #
' Demonstrates: sequential file write and read

Sub DemoFileIO()
    Dim fileNum As Integer
    Dim line As String
    fileNum = FreeFile

    ' Write to file
    Open "test_output.txt" For Output As #fileNum
    Print #fileNum, "Line 1: Hello from VB6"
    Print #fileNum, "Line 2: File I/O demo"
    Close #fileNum

    ' Read from file
    fileNum = FreeFile
    Open "test_output.txt" For Input As #fileNum
    Do While Not EOF(fileNum)
        Line Input #fileNum, line
        MsgBox line
    Loop
    Close #fileNum
End Sub
