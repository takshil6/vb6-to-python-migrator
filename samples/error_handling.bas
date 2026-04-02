' error_handling.bas — On Error GoTo and Resume Next
' Demonstrates: structured error handling in VB6

Sub DemoErrorHandling()
    Dim x As Integer
    Dim result As Double

    ' On Error GoTo: jump to a label on error
    On Error GoTo ErrorHandler

    x = 0
    result = 10 / x  ' Division by zero — triggers error

    MsgBox "Result: " & result
    Exit Sub

ErrorHandler:
    MsgBox "Error " & Err.Number & ": " & Err.Description, vbCritical, "Error"
    Resume Next  ' Continue execution after the line that caused the error
End Sub

Sub DemoResumeNext()
    ' On Error Resume Next: silently skip errors
    On Error Resume Next

    Dim badValue As Integer
    badValue = CInt("not_a_number")  ' Would error; Resume Next silently ignores it

    MsgBox "After bad cast, badValue = " & badValue  ' badValue remains 0
    On Error GoTo 0  ' Re-enable normal error handling
End Sub
