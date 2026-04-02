' functions.bas — Function with return value + Sub with ByVal / ByRef params
' Demonstrates: Function vs Sub, ByVal (pass by value), ByRef (pass by reference)

Function AddNumbers(ByVal a As Integer, ByVal b As Integer) As Integer
    AddNumbers = a + b
End Function

Sub DoubleValue(ByRef x As Integer)
    x = x * 2
End Sub

Sub DemoFunctions()
    Dim result As Integer
    Dim value As Integer

    result = AddNumbers(3, 7)
    MsgBox "3 + 7 = " & result

    value = 5
    DoubleValue value
    MsgBox "Doubled: " & value  ' Prints 10 — ByRef mutated the variable
End Sub
