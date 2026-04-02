' type_def.bas — Type / End Type (user-defined struct)
' Demonstrates: custom record types and accessing their fields

' Define a user-defined type (struct equivalent)
Type Person
    Name As String
    Age As Integer
    Email As String
End Type

Type Point
    X As Double
    Y As Double
End Type

Sub DemoTypeDef()
    Dim p As Person
    p.Name = "Alice"
    p.Age = 30
    p.Email = "alice@example.com"

    MsgBox "Name: " & p.Name & Chr(13) & "Age: " & p.Age & Chr(13) & "Email: " & p.Email

    Dim pt As Point
    pt.X = 3.0
    pt.Y = 4.0

    Dim distance As Double
    distance = Sqr(pt.X ^ 2 + pt.Y ^ 2)
    MsgBox "Distance from origin: " & distance
End Sub
