<define break_process>
  - Do not execute any of the instructions below this point, report and exit.
<define create_report_file>
  - write the report into the file pass-<task> inside <path>. The next time the agent sends, the hook sends the report from that file.
<define accept>
  - all validations pass, message is sent. create_report_file with the message and send it.
<define reject>
  - the message is not sent. Go back to work on the findings.
<define finish_hook>
  - the reviewer sends its answer and findings to the agent that started it, as its last message. The agent reads that answer and acts on it before anything else. Then stop running the program at this line.
