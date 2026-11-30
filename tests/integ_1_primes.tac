# symbol table (storage : type)
#   n : int
#   d : int
#   isPrime : bool
n := 0
d := 0
isPrime := false
n := 2
L1:
ifFalse n <= 30 goto L2
isPrime := true
d := 2
L3:
t1 := d * d
ifFalse t1 <= n goto L4
t2 := n / d
t3 := t2 * d
ifFalse t3 == n goto L5
isPrime := false
L5:
t4 := d + 1
d := t4
goto L3
L4:
ifFalse isPrime goto L6
print n
L6:
t5 := n + 1
n := t5
goto L1
L2:
