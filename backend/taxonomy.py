"""The fixed list of concepts and misconceptions, written by hand.

A closed list lets plain code count repeats. Free-text labels would give a
different name to the same mistake each time.
"""

CONCEPTS = {
    "distance_displacement": "Distance and displacement",
    "speed_velocity": "Speed and velocity",
    "acceleration": "Acceleration",
    "motion_graphs": "Motion graphs",
    "first_law": "First law and inertia",
    "second_law": "Second law: force, mass, acceleration",
    "third_law": "Third law: action and reaction",
    "momentum": "Momentum",
}

# id: (home concept, the wrong idea, activity to try, question to ask next)
MISCONCEPTIONS = {
    "distance_equals_displacement": (
        "distance_displacement", "Distance and displacement are the same",
        "Mark start and end on a number line, then trace the path in another colour.",
        "You walk 8 m forward and 8 m back. What are your distance and displacement, and why?"),
    "speed_equals_velocity": (
        "speed_velocity", "Speed and velocity always have the same value",
        "Time a round trip and work out both average speed and average velocity.",
        "A runner finishes one lap where they started. Compare average speed and velocity."),
    "flat_vt_line_means_rest": (
        "motion_graphs", "A flat velocity-time line means the object is stopped",
        "Draw velocity-time graphs for a parked car and a steadily moving car.",
        "A velocity-time graph is flat at 5 m/s. Describe the motion and explain."),
    "motion_needs_force": (
        # Covers both "moving means accelerating" and "motion uses up the force"
        "first_law", "Motion needs a continuing force or acceleration",
        "Roll a toy car on cloth, paper and wood and compare how far it goes.",
        "A puck slides on perfectly smooth ice after one push. What happens next, and why?"),
    "braking_pushes_forward": (
        "first_law", "A forward force throws passengers when a vehicle brakes",
        "List every force on a passenger just as the bus brakes.",
        "Why does a standing passenger lurch forward when a bus stops suddenly?"),
    "heavier_accelerates_more": (
        "second_law", "More mass gives more acceleration for the same force",
        "Push an empty box and a full box with the same effort and compare.",
        "The same 6 N net force acts on 1 kg and on 3 kg. Which accelerates more, and why?"),
    "third_law_needs_air": (
        "third_law", "A rocket needs air to push against",
        "Release a balloon and name the two objects pushing on each other.",
        "How can a rocket speed up in empty space? Name the two forces."),
    "third_law_forces_cancel": (
        "third_law", "Action and reaction cancel each other",
        "Draw the two forces on two separate objects.",
        "Action and reaction are equal and opposite. Why can things still move?"),
    "momentum_is_speed": (
        "momentum", "Speed, not momentum, is conserved or simply passed on",
        "Work out mass times velocity before and after two carts join.",
        "A 1 kg cart at 6 m/s sticks to a 2 kg cart at rest. Find the speed and explain."),
}

# Which tags in recommended_resources.json suit each concept
RESOURCE_TAGS = {
    "distance_displacement": "motion_graphs",
    "speed_velocity": "motion_graphs",
    "acceleration": "motion_graphs",
    "motion_graphs": "motion_graphs",
    "first_law": "friction_forces",
    "second_law": "friction_forces",
    "third_law": "third_law",
    "momentum": "momentum",
}
