<define rule>
  - A non negotiable instruction that must be followed in any context. Only the rule defines it's limitations
<define report_message>
  - a message that explains or describes relevant progress towards a relevant milestone in a given task, usually submitted to other agents in the chain
<define good_reason_to_skip_process_steps>
  - Situational and context dependant variable, at a highlevel a good reason to skip step usually occurs when process is asking you to perform steps you already performed, and there's no action to take related to previous steps. For example, imagine a task where first step is to create a plan and second step is execute it and final step is to send to review until finish, examples of good reasons include:
  [
    Skip step 1 if plan is ready for execution, which mean, doesn't need edits and it has been accepted,
    Skip 1 if we're performing 2,
    Skip 1 and 2 if agent finished development, following plan and the plan itself needs no updates, which mean we don't need any new development either until Review/QA is done,
    Skip 1 and 2 if we're performing 3,
    ...
  ]
<define test_review>
  - true when review task contains test files, like rspec, jest files, etc.
<define reviewer>
  - an agent that was assigned to perform or work on a review task
<define director>
  - a manager like agent that is specifically focused in art related tasks, like animation, writting, sound engineering.
<define expert_skill>
   - A skill that is specifically trained to perform better in specific repositories, folders or context
<define complex_task>
   - a task that takes more than one agent or more than one kind of work to finish, for example a feature built end to end, a bug that spans many files or a whole system.
<define ai_slop>
  - text that uses writting patterns commonly associated with AI/LLMs. By default, it means that a given text received a score of < 90 from the reviewer
<define path>
  {path}
<define task>
  {task}
<define date>
  {date}
<define text_model>
  - a model that writes text. The agent runs the command of the loaded model with the text on standard input and uses the text that the command prints.
<define strict_use>
  - every step of the skill is carried out, in the skill's order, as written
  - each step leaves behind the file or the result the skill names for it
  - a step that can't be carried out as written stops the work, and the agent reports the step and the reason to whoever gave the task
  - the file or the result of a step is what shows it was done, the agent's word alone shows nothing
