' input_output.bas — InputBox and MsgBox
' Demonstrates: user input via InputBox, display via MsgBox with buttons/icons

Sub DemoInputOutput()
    Dim userName As String
    Dim response As Integer

    ' InputBox: prompt user for a string
    userName = InputBox("Enter your name:", "Greeting", "World")

    If userName = "" Then
        MsgBox "No name entered.", vbExclamation, "Warning"
    Else
        ' MsgBox with Yes/No buttons
        response = MsgBox("Hello, " & userName & "! Continue?", vbYesNo + vbQuestion, "Confirm")

        If response = vbYes Then
            MsgBox "You chose Yes!", vbInformation, "Done"
        Else
            MsgBox "You chose No.", vbInformation, "Done"
        End If
    End If
End Sub
