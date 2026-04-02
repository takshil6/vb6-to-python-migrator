' for_loop.bas — For / Next loop with Step
' Demonstrates: counting up and counting down with Step

Sub DemoForLoop()
    Dim i As Integer
    Dim total As Integer
    total = 0

    ' Count up by 1
    For i = 1 To 10
        total = total + i
    Next i

    MsgBox "Sum 1-10: " & total

    ' Count down by 2
    For i = 10 To 0 Step -2
        MsgBox "i = " & i
    Next i
End Sub
