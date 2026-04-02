' conditionals.bas — If / ElseIf / Else
' Demonstrates: conditional branching with multiple branches

Sub DemoConditionals()
    Dim score As Integer
    score = 75

    If score >= 90 Then
        MsgBox "Grade: A"
    ElseIf score >= 80 Then
        MsgBox "Grade: B"
    ElseIf score >= 70 Then
        MsgBox "Grade: C"
    Else
        MsgBox "Grade: F"
    End If
End Sub
