# Map synthesized private held-register names to their coherent mailbox owner.
# Both plain and VHDL generate-qualified register names are supported.
proc kd11_mailbox_owner {cell} {
 if {![regexp {^(.*)/(?:[^/]*\.)?held_reg\[[0-9]+\]$} $cell -> owner]} {
  error "Unrecognized coherent mailbox source register: $cell"
 }
 return $owner
}
