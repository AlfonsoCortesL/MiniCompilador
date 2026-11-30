# symbol table (storage : type)
#   i : int
#   sum : int
#   n : int
i := 0
sum := 0
n := 0
i := 1
sum := 0
L1:
ifFalse i <= 10 goto L2
t1 := sum + i
sum := t1
t2 := i + 1
i := t2
goto L1
L2:
print sum
n := 3
L3:
ifFalse n > 0 goto L4
print n
t3 := n - 1
n := t3
goto L3
L4:
