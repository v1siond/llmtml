# check order

Runs before an order is sent to the kitchen

## Steps

Carry out these steps in order. Read the condition of a step first: when it is false, skip the step and everything under it. When you can't carry out a step, stop there and report the step and the reason to whoever gave you these instructions.

1. If this is an order that arrived after closing time: carry out Check Stock. Counts what is left.
    - Rule: The person who prepares orders executes every statement.
    1. Count the plates.
    2. If the order is an order that arrived after closing time: the order goes back to the waiter. Tell the waiter the reason.
    3. Carry out Open Day.
        1. If the door is closed: the order goes back to the waiter. Tell the waiter the reason.
2. Carry out Check Stock for the bar. Counts what is left.
    - Rule: The person who prepares orders executes every statement.
    1. Count the plates.
    2. If the order is an order that arrived after closing time: the order goes back to the waiter. Tell the waiter the reason.
    3. Carry out Open Day.
        1. If the door is closed: the order goes back to the waiter. Tell the waiter the reason.
3. Carry out Close Day. Ends the day.
    1. Turn off the lights.
4. Never repeat the process Close Day (processes/night.md) on a monday.
5. Do this and keep the result as total:
    1. Carry out Close Day. Ends the day.
        1. Turn off the lights.
