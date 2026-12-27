<define reject>
  - the order goes back to the waiter. Tell the waiter the reason.
<define close_order>
  - write the bill of <table> into the book
<define fill_book>
  - write the bill
  - close the book
<define load_attempts>
  - load the attempts file if it exists
  - create the file with 0 if it doesn't exist
<define calm>
  <if the guest is angry>
    - offer a coffee
  - wave
<define greet>
  <calm>
  - offer a chair if the guest is tired
    - bring a glass of water
  - smile
