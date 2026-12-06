#!/usr/bin/env python3
"""Exhaustively verify the adapter's extended Gray/full/address identities."""
for n in range(1,8):
 size=1<<n;mask=size-1;states=2*size
 gray=lambda x:(x%states)^((x%states)>>1)
 def address(g):
  return (g&mask)^(((g>>n)&1)<<(n-1))
 for reader in range(states):
  assert (gray(reader)^gray(reader+1)).bit_count()==1
  for distance in range(size+1):
   writer=(reader+distance)%states
   assert (gray(writer)==(gray(reader)^(3<<(n-1)))) == (distance==size)
  assert address(gray(reader))==gray(reader%size)
  assert address(gray(reader))==address(gray(reader+size))
 assert len({address(gray(x)) for x in range(size)})==size
 print(f'PASS Gray identities:depth={size},single-bit wrap transitions,full iff distance=capacity,physical address fold')
