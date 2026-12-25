<define rule>
  A non negotiable instruction that must be followed in any context. Only the rule defines it's limitations
<define report_message>
  a message that explains or describes relevant progress towards a relevant milestone in a given task, usually submitted to other agents in the chain
<define good_reason_to_skip_process_steps>
  Situational and context dependant variable, at a highlevel a good reason to skip step usually occurs when process is asking you to perform steps you already performed, and there's no action to take related to previous steps. For example, imagine a task where first step is to create a plan and second step is execute it and final step is to send to review until finish, examples of good reasons include:
  [
    Skip step 1 if plan is ready for execution, which mean, doesn't need edits and it has been accepted,
    Skip 1 if we're performing 2,
    Skip 1 and 2 if agent finished development, following plan and the plan itself needs no updates, which mean we don't need any new development either until Review/QA is done,
    Skip 1 and 2 if we're performing 3,
    ...
  ]
<define test_review>
  true when review task contains test files, like rspec, jest files, etc.
<define reviewer>
  an agent that was assigned to perform or work on a review task
<define director>
  a manager like agent that is specifically focused in art related tasks, like animation, writting, sound engineering.
<define break_process>
  Do not execute any of the instruction below this point, report and exit.
<define expert_skill>
   A skill that is specifically trained to perform better in specific repositories, folders or context
<define complex_task>
   a task that takes more than one agent or more than one kind of work to finish, for example a feature built end to end, a bug that spans many files or a whole system.
<define ai_slop>
  text that uses writting patterns commonly associated with AI/LLMs. By default, it means that a given text received a score of < 90 from the reviewer
<define path>
  {path}
<define task>
  {task}
<define date>
  {date}
<define create_report_file>
  write the report into the file pass-<task> inside <path>. The next time the agent sends, the hook sends the report from that file.
<define accept>
  all validations pass, message is sent. create_report_file with the message and send it.
<define reject>
  the message is not sent. Go back to work on the findings.
<define finish_hook>
  the reviewer sends its answer and findings to the agent that started it, as its last message. The agent reads that answer and acts on it before anything else. Then stop running the program at this line.
<define text_model>
  a model that writes text. The agent runs the command of the loaded model with the text on standard input and uses the text that the command prints.
