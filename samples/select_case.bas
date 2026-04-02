' select_case.bas — Select Case with multiple cases and Case Else
' Demonstrates: Select Case as switch/match equivalent

Sub DemoSelectCase()
    Dim day As Integer
    day = 3

    Select Case day
        Case 1
            MsgBox "Monday"
        Case 2
            MsgBox "Tuesday"
        Case 3
            MsgBox "Wednesday"
        Case 4
            MsgBox "Thursday"
        Case 5
            MsgBox "Friday"
        Case 6, 7
            MsgBox "Weekend"
        Case Else
            MsgBox "Invalid day"
    End Select
End Sub
