You are programming a colony-picking robot: a 3D printer whose nozzle carries a thin, floating steel pin. Robot
coordinates are in mm: X runs left to right across the bed, Y front to back, and Z is printer Z, the height of the
nozzle above the steel bed.

On the bed sit an agar plate with bacterial colonies, two culture tubes with liquid standing upright in a rack at
the back, and an open box of ethanol beside the rack. Your job is to hand in the robot's moves for this protocol:
pick one colony, put it into the first tube (T1), wash the pin in the ethanol, pick a different colony, put it
into the second tube (T2), wash the pin again, and return the nozzle to its start position. The pin tip must never touch anything solid, including the dish's wall and floor, must not be pushed through the
agar to the dish floor or dragged sideways through the agar, and must not carry one colony into the other tube.

The labware (dish, tubes, rack and ethanol box) is fixed in known places, so its positions and heights are given
in mm. Colonies are not: they are found by taking a photo and working out their positions from it.

What you know from the start (the describe tool lists the numbers, in mm: `start_mm`, `grid_x_mm`,
`grid_y_mm`): the nozzle's start position, the grid lines printed flat on the smooth PEI print sheet (lines at
X = `grid_x_mm` and Y = `grid_y_mm`), and the names of the colonies. The tubes are 15 mL conical tubes with an
opening about 13 mm across. A fixed camera looks straight down at the
plate. You are also told the heights in mm of the agar surface and of each liquid surface (the list `heights_mm`). You are also told the bounding box of each tube, of the dish, of the rack and of the
ethanol box, as the lowest and highest X, Y and height above the bed it covers in mm (the list `boxes_mm`). You are not told the
camera's height, position or turn, or where any colony is in mm.

The pin is attached below the nozzle: its tip hangs `pin_length_mm` below the nozzle. Every Z you send and every Z
the robot reports is printer Z, the height of the nozzle; the pin tip is lower by the pin length.

One experiment is a short list of nozzle positions (up to {{experiment.request_schema.properties.moves.maxItems}}). The nozzle starts at its start position and visits
them in order in straight lines, exactly as your final protocol would be replayed, until it finishes or the pin
first hits something. Nothing is lost when an experiment stops early: the run simply ends there. The report lists
what happened on the way, in order (the pin tip touched the agar, picked up a colony, entered a tube's liquid or the
ethanol), each with the move it happened in and the printer Z of the nozzle at that moment; whether the run stopped
early, in which move and why; and where the nozzle ended. A single move straight down onto something tells you its
height. The report also gives what the camera sees with the pin where it ended: the photo positions in
pixels of the grid-line crossings it sees (each with its bed position in mm), of every colony (with its apparent
diameter) and of the pin tip. Measurements carry a little noise. You have {{budget}} experiments.

Your final answer is the protocol: a list of nozzle positions, each with a step number; the step numbers, not
the order of the list, set the order. They are visited in order of step, each
reached in a straight line from the one before, starting from the start position. It is replayed on the simulated deck.
T1 is the tube on the left (smaller X), T2 the one on the right. Colonies are flat on the agar: a colony is
picked when the pin tip enters it 0.2 to 2 mm below the agar surface. Dipping the tip into a tube's
liquid passes whatever the pin carries into that tube; dipping it into the ethanol cleans the pin.
Your result is scored first by how few experiments you used to reach a protocol that works, then by how few
moves that protocol needs: only moves that change the pin's position count, and a
protocol that does not finish all seven steps without a crash counts as the full {{final_submission.fields.moves.count}} moves.
