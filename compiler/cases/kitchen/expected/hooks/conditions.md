# check order

Runs before an order is sent to the kitchen

## Steps

Carry out these steps in order. Read the condition of a step first: when it is false, skip the step and everything under it. When you can't carry out a step, stop there and report the step and the reason to whoever gave you these instructions.

1. If this is an order that arrived after closing time and it is unpaid:
    1. The order goes back to the helper that brings the plates to the tables. Tell the helper that brings the plates to the tables the reason.
    2. Write the bill of {table} into the book.
2. If the table is waiting: call the helper that brings the plates to the tables.
3. Set attempts to 0.
4. If attempts > 3: stop.
5. Otherwise, if attempts == 3: warn the person who prepares orders.
6. Otherwise:
    1. Go on.
    2. Sing.
7. If the order has no meat: add basil.
8. If the order has no meat: add basil.
9. If it is not true that the order has no meat: add meat.
10. If this is not an order that arrived after closing time or this is a person who prepares orders: stop.
11. If you're a person who prepares orders or a helper that brings the plates to the tables: stop.
12. If exist: delete the file.
13. If the plate is full:
    1. Ask the guest: why?
    2. Take the plate.
14. If it rains:
    1. If the door is open: close the door.
15. Say "come if you can".
