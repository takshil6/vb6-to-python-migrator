' arrays.bas — Fixed array, ReDim, and loop over array
' Demonstrates: Dim arr(), ReDim, 0-based indexing, For loop over array

Sub DemoArrays()
    Dim fruits(2) As String  ' Fixed size: indices 0, 1, 2
    fruits(0) = "Apple"
    fruits(1) = "Banana"
    fruits(2) = "Cherry"

    Dim i As Integer
    For i = 0 To 2
        MsgBox fruits(i)
    Next i

    ' Dynamic array with ReDim
    Dim scores() As Integer
    ReDim scores(4)  ' 5 elements: 0-4
    For i = 0 To 4
        scores(i) = (i + 1) * 10
    Next i

    MsgBox "Last score: " & scores(4)
End Sub
