' math_ops.bas — Basic arithmetic and built-in math functions
' Demonstrates: +, -, *, /, ^, Mod, Int(), Abs(), Sqr()

Sub DemoMathOps()
    Dim a As Double
    Dim b As Double
    a = 17.0
    b = 5.0

    MsgBox "a + b   = " & (a + b)
    MsgBox "a - b   = " & (a - b)
    MsgBox "a * b   = " & (a * b)
    MsgBox "a / b   = " & (a / b)        ' Floating-point division
    MsgBox "a \ b   = " & (a \ b)        ' Integer division
    MsgBox "a Mod b = " & (a Mod b)      ' Remainder
    MsgBox "a ^ 2   = " & (a ^ 2)        ' Exponentiation

    MsgBox "Int(3.9)  = " & Int(3.9)     ' Floor
    MsgBox "Abs(-7.5) = " & Abs(-7.5)   ' Absolute value
    MsgBox "Sqr(144)  = " & Sqr(144)    ' Square root
End Sub
