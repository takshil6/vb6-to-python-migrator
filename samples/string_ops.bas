' string_ops.bas — String functions and concatenation
' Demonstrates: Len, Mid, Left, Right, UCase, Trim, & operator

Sub DemoStringOps()
    Dim s As String
    s = "  Hello, World!  "

    MsgBox "Original : [" & s & "]"
    MsgBox "Trimmed  : [" & Trim(s) & "]"
    MsgBox "UCase    : " & UCase(Trim(s))
    MsgBox "Len      : " & Len(Trim(s))
    MsgBox "Left(5)  : " & Left(Trim(s), 5)
    MsgBox "Right(6) : " & Right(Trim(s), 6)
    MsgBox "Mid(8,5) : " & Mid(Trim(s), 8, 5)

    ' Concatenation with &
    Dim greeting As String
    greeting = "Hello" & ", " & "World" & "!"
    MsgBox greeting
End Sub
