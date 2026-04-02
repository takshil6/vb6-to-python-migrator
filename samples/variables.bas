' variables.bas — Variable declarations
' Demonstrates: Dim with Integer, String, Double, Boolean types

Sub DemoVariables()
    Dim count As Integer
    Dim name As String
    Dim price As Double
    Dim isActive As Boolean

    count = 42
    name = "Alice"
    price = 9.99
    isActive = True

    MsgBox "Name: " & name & ", Count: " & count
End Sub
