# Fail if the primary system clock lacks an explicit global clock buffer.
set found {}
foreach cell [get_cells -hier -filter {REF_NAME == BUFG || REF_NAME == BUFGCTRL}] {
 foreach clock [get_clocks -quiet -of_objects [get_pins ${cell}/O]] {
  if {[get_property NAME $clock] eq "sys"} {lappend found $cell}
 }
}
if {![llength $found]} {error "System clock sys has no global BUFG distribution"}
puts "PASS SYSTEM GLOBAL CLOCK BUFFER: $found"
# A BUFG somewhere in sys is insufficient: reject direct raw-clock fanout.
set raw_pin [get_pins -quiet clk_IBUF_inst/O]
if {![llength $raw_pin]} {error "Cannot identify external clk IBUF output"}
set raw_net [get_nets -segments -of_objects $raw_pin]
foreach pin [get_pins -leaf -of_objects $raw_net -filter {DIRECTION == IN}] {
 set cell [get_cells -of_objects $pin]
 set ref [get_property REF_NAME $cell]
 if {$ref ni {BUFG BUFGCTRL}} {error "Raw sys clock bypasses BUFG at $pin ($ref)"}
}
puts "PASS RAW SYSTEM CLOCK FANOUT: global buffers only"
