# symbol table (storage : type)
#   x : int
#   p : bool
#   q : bool
x := 0
p := false
q := false
x := 4
t1 := x > 3
p := t1
t2 := ! p
t3 := t2
if t3 goto L1
t4 := x == 4
t3 := t4
L1:
q := t3
print p
print q
t5 := x != 4
t6 := t5
ifFalse t6 goto L2
t6 := p
L2:
print t6
