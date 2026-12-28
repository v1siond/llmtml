<define retry_order>
  <if the order is lost>
    - ask the customer again
  attempts = 1
<define set_tables>
  names = [ana, luis]
  - wake up <names>
  chairs = 8
<define prepare>
  <set_tables>
  - open the door
<define check_back>
  - wait for the waiter
    <if the waiter is ill>
      - close the kitchen
      spoons = 12
  - polish <spoons>
<define date>
  - {date}
<define next_day>
  date = tomorrow
  - turn the page of the calendar
# an action reads what its program sets
<define add_salt>
  - add <late_tables> spoons of salt to the water
# its own name, in a condition
<define late>
  - hurry
    <if late>
      - ring the bell
# another action sets the value of this name, and the next one reads it
<define benches>
  - the benches by the window
<define book_benches>
  benches = 4
  - open the book
<define lay_benches>
  - lay <benches>
<define formula>
  price = cost and tip
