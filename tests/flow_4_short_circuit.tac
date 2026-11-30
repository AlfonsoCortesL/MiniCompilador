# symbol table (storage : type)
#   x : int
x := 0
x := 0
t1 := x != 0
t2 := t1
ifFalse t2 goto L1
t3 := 10 / x
t4 := t3 > 1
t2 := t4
L1:
if t2 goto L2
print 0
goto L3
L2:
print 1
L3:
t5 := x == 0
t6 := t5
if t6 goto L4
t7 := 10 / x
t8 := t7 > 1
t6 := t8
L4:
if t6 goto L5
print 0
goto L6
L5:
print 1
L6:
