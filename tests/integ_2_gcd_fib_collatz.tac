# symbol table (storage : type)
#   a : int
#   b : int
#   f1 : int
#   f2 : int
#   tmp : int
#   k : int
#   c : int
#   steps : int
a := 0
b := 0
a := 48
b := 18
L1:
ifFalse a != b goto L2
if a > b goto L3
t1 := b - a
b := t1
goto L4
L3:
t2 := a - b
a := t2
L4:
goto L1
L2:
print a
f1 := 0
f2 := 0
tmp := 0
k := 0
f1 := 0
f2 := 1
k := 0
L5:
ifFalse k < 10 goto L6
print f1
t3 := f1 + f2
tmp := t3
f1 := f2
f2 := tmp
t4 := k + 1
k := t4
goto L5
L6:
c := 0
steps := 0
c := 27
steps := 0
L7:
ifFalse c != 1 goto L8
t5 := c / 2
t6 := t5 * 2
if t6 == c goto L9
t7 := 3 * c
t8 := t7 + 1
c := t8
goto L10
L9:
t9 := c / 2
c := t9
L10:
t10 := steps + 1
steps := t10
goto L7
L8:
print steps
