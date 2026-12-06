open_checkpoint evidence/full-12-pads-real/synth.dcp
foreach kind {GTPE2_CHANNEL MMCME2_ADV PLLE2_ADV BUFHCE} {
 foreach s [lsort -dictionary [get_sites -filter "SITE_TYPE == $kind"]] {
  puts "REGION $s [get_clock_regions -of_objects $s]"
 }
}
