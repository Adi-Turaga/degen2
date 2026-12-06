package require ::quartus::project
package require ::quartus::flow

set project [lindex $argv 0]
set n [lindex $argv 1]
set num_elements [lindex $argv 2]
set us_pulses [lindex $argv 3]
set pa_pulses [lindex $argv 4]

project_open -force $project

set_parameter -name N $n
set_parameter -name NUM_ELEMENTS $num_elements
set_parameter -name US_PULSES $us_pulses
set_parameter -name PA_PULSES $pa_pulses

export_assignments
execute_flow -compile
project_close