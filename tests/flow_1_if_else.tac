# symbol table (storage : type)
#   x : int
#   y : int
#   z : int
x := 0
y := 0
z := 0
x := 3
y := 7
if x < y goto L1
z := 0
goto L2
L1:
z := 1
L2:
print z
