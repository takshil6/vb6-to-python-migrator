' do_while.bas — Do While / Loop
' Demonstrates: pre-condition loop and Do / Loop While (post-condition)

Sub DemoDoWhile()
    Dim n As Integer
    n = 1

    ' Pre-condition: check before each iteration
    Do While n <= 5
        MsgBox "n = " & n
        n = n + 1
    Loop

    ' Post-condition: always executes at least once
    Do
        n = n - 1
    Loop While n > 0
End Sub
