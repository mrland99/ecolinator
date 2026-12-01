You are programming a colony-picking robot: a 3D printer whose nozzle carries a thin, floating steel pin. Robot
coordinates are in mm: X runs left to right across the bed, Y front to back, and Z is printer Z, the height of the
nozzle above the steel bed.

On the bed sit an agar plate with bacterial colonies, two culture tubes with liquid standing upright in a rack at
the back, and an open box of ethanol beside the rack. Your job is to hand in the robot's moves for this protocol:
pick one colony, put it into the first tube (T1), wash the pin in the ethanol, pick a different colony, put it
into the second tube (T2), wash the pin again, and return the nozzle to its start position. The pin tip must never touch anything solid, including the dish's wall and floor, must not be pushed through the
agar to the dish floor or dragged sideways through the agar, and must not carry one colony into the other tube.

What you know from the start (the describe tool lists the numbers, in mm: `start_mm`, `grid_x_mm`, `grid_y_mm`,
`pin_length_mm`): the nozzle's start position, the grid lines printed flat on the smooth PEI print sheet (lines at
X = `grid_x_mm` and Y = `grid_y_mm`), and the pin's length. The grid lines and the pin are your only references in mm: everything else appears in the pictures in pixels,
and you convert pixels to mm yourself. You are told nothing else about the deck: where the
dish, the colonies, the tubes and the ethanol box are, and every height, you read from the pictures.

The pin is attached below the nozzle: its tip hangs `pin_length_mm` below the nozzle. Every Z you send and every Z
the robot reports is printer Z, the height of the nozzle; the pin tip is lower by the pin length.

One experiment is a short list of nozzle positions (up to {{experiment.request_schema.properties.moves.maxItems}}). The nozzle starts at its start position and visits
them in order in straight lines, exactly as your final protocol would be replayed, until it finishes or the pin
first hits something. Nothing is lost when an experiment stops early: the run simply ends there. The report lists
what happened on the way, in order (the pin tip touched the agar, picked up a colony, entered a tube's liquid or the
ethanol), each with the move it happened in and the printer Z of the nozzle at that moment; whether the run stopped
early, in which move and why; and where the nozzle ended. A single move straight down onto something tells you its
height. Then two cameras take one square-on picture each (no perspective), saved as PNG files whose paths
are in the report: `top_image` looks straight down at the whole bed, and `side_image` looks at the deck from the
front. Both pictures use the same, unknown number of pixels per mm and the same horizontal offset, so a robot X
falls on the same image column in both; image rows grow toward the front of the bed (top image) and downward (side
image). The pin is always in frame, so its known length gives the scale. Measurements carry a little noise. You have
{{budget}} experiments.

Colours in both pictures (red, green, blue): print sheet (62, 72, 62) with dashed grid lines (205, 210, 195);
colonies (230, 110, 80); agar (245, 225, 150); dish wall (200, 170, 90); tube wall (30, 90, 200); tube liquid
(150, 200, 255); rack (150, 150, 150); ethanol box wall (0, 120, 110); ethanol (120, 220, 210); nozzle
(255, 140, 0); pin (60, 60, 60); pin tip (220, 0, 0). The side picture's background is (235, 235, 235) and the bed
is (90, 90, 90).

Your final answer is the protocol: a list of nozzle positions, each with a step number; the step numbers, not
the order of the list, set the order. They are visited in order of step, each
reached in a straight line from the one before, starting from the start position. It is replayed on the simulated deck.
T1 is the tube on the left (smaller X), T2 the one on the right. Colonies are flat on the agar: a colony is
picked when the pin tip enters it 0.2 to 2 mm below the agar surface. Dipping the tip into a tube's
liquid passes whatever the pin carries into that tube; dipping it into the ethanol cleans the pin.
Your result is scored first by how few experiments you used to reach a protocol that works, then by how few
moves that protocol needs: only moves that change the pin's position count, and a
protocol that does not finish all seven steps without a crash counts as the full {{final_submission.fields.moves.count}} moves.
