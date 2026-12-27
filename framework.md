# Description doc for AITML/LLMTML language

Instructions and information act as xml labels, you want to keep them short and ensure they describe the action to take as simply as possible.
There's many ways to structure the code, the most common is the html/xml tags approach.

## Example:

```
<SKill Name>
  My Skill
</Skill Name>
```

The advantage of llms is that they don't need a specific markup language, you can be as specific and as vague as you want or need.
You are free to build any type of format too, which means you can even play with python like syntax.

```
<Skill Information>
  <Name>
     My Skill
  <Description>
     A cool skill that does something cooler
```
The main thing is to build the system in a "pseudo code" way, which means, design and architect the system, run the process manually with the design, then test it with the model.
You can build test suites that run agents through the process with easy or small tasks, so you don't lose too many tokens.
You can also use your real work as a test for the system and optimize as you find gaps and issues. Both approaches have use cases, it'll depend on the context.

## Use any format, standard or paradigm
You can make the systems with a rails like format or an elixir like format, basically use your favorite language approach with xml like tags.
You can also build systems with OOP or functional, and use pattern matching to drive the llm.
Below is an example program written in llmtml. It runs a hook that validates the agents' reports and, given a series of conditions, accepts or rejects them.

## Example:

```
<hook description>
  - Runs after agents send message, it starts a reviewer agent that identifies and evaluates reports messages, if report it's compliant with human language, it accepts it. if it doesn't, it rejects it and runs a skill validation protocol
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


<define ai_slop>
  - text that uses writting patterns commonly associated with AI/LLMs. By default, it means that a given text received a score of < 90 from the reviewer
<define mandatory_skills>
  - processes and skills configured to load by all agents in addition to the skills assigned to the agent by the manager and/or skills.
  - For example, if an agent was assigned an animation task, it'll have skills like animation, draw-character, in addition to communication, in-your-own-words and any other skill assigned by managers and the claude config.
  
<if "is this a report_message?" is true and you're not a reviewer>
  retries = <load <date>-<task>-retry file inside <path>, create file if it doesn't exist with 0>
  <create_report_file and finish_hook if report was already sent, accept>
  <start reviewer agent>
  <if retries > 3>
    - delete <date>-<task>-retry if exist
    - report issues to manager and prompt him to deal with the problematic agent
    <reject and finish_hook>
  - Ask questions to agent: Are mandatory_skills loaded and did you follow the process strictly from said skills?
  <if agent answer is true>
    - delete <date>-<task>-retry if exist
    <accept, create_report_file and finish_hook>
  <if the only skill that failed is language, which mean text is ai_slop>
    - instruct agent to reload communication skill follow strictly
    - delete <date>-<task>-retry if exist
    - fix and replace agents report
    <accept, create_report_file and finish_hook>
  <ask question: why? if mandatory_skills other than language failed>
    <if agent has good_reason?>
      - delete <date>-<task>-retry if exist
      - fix and replace agents report
      <accept, create_report_file and finish_hook>
    - instruct agent to load mandatory_skills and validate it's work against the skills process
    - increase retries + 1
    <reject and finish_hook>
  - send your answer and findings to the agent that started you and finish_hook

```

## We can refactor the code to share info across many hooks or skills

## Example:

```
# llmtml/concepts.md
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
  - {path}
<define task>
  - {task}
<define date>
  - {date}
<define text_model>
  - a model that writes text. The agent runs the command of the loaded model with the text on standard input and uses the text that the command prints.


# llmtml/actions.md
<define break_process>
  - Do not execute any of the instruction below this point, report and exit.
<define create_report_file>
  - write the report into the file pass-<task> inside <path>. The next time the agent sends, the hook sends the report from that file.
<define accept>
  - all validations pass, message is sent. create_report_file with the message and send it.
<define reject>
  - the message is not sent. Go back to work on the findings.
<define finish_hook>
  - the reviewer sends its answer and findings to the agent that started it, as its last message. The agent reads that answer and acts on it before anything else. Then stop running the program at this line.


# shared/concepts.md
<define mandatory_skills>
  - processes and skills configured to load by all agents in addition to the skills assigned to the agent by the manager and/or skills.
  - For example, if an agent was assigned an animation task, it'll have skills like animation, draw-character, in addition to communication, in-your-own-words and any other skill assigned by managers and the claude config.
<define agent_manager>
  - the top and main agent that manages multilayer harness, usually running through company-manager skill or autodevelopment.


# processes/validate_skills_process.llmtml
<Process Name>
  - Validate Skills Processes
<Process description>
  - Validates that mandatory and assigned skills were loaded and strictly followed by a given Agent.
<Process Rules>
  - All questions, validations and writting actions from the program are executed by the Reviewer agent. Acceptance and Rejection is also handled by the reviewer.
  - Agent answers reviewer questions, instructions and veredict.
<load report_message, good_reason_to_skip_process_steps as good_reason, ai_slop from llmtml/concepts.md>
<load mandatory_skills from shared_folder_path/concepts.md>
<process>
  retries = <load <date>-<task>-retry file inside <path>, create file if it doesn't exist with 0>
  <create_report_file and finish_hook if report was already sent, accept>
  <start reviewer agent>
  <if retries > 3>
    - delete <date>-<task>-retry if exist
    - report issues to manager and prompt him to deal with the problematic agent
    <reject and finish_hook>
  - Ask questions to agent: Are mandatory_skills loaded and did you follow the process strictly from said skills?
  <if agent answer is true>
    - delete <date>-<task>-retry if exist
    <accept, create_report_file and finish_hook>
  <if the only skill that failed is language, which mean text is ai_slop>
    - instruct agent to reload communication skill follow strictly
    - delete <date>-<task>-retry if exist
    - fix and replace agents report
    <accept, create_report_file and finish_hook>
  <ask question: why? if mandatory_skills other than language failed>
    <if agent has good_reason?>
      - delete <date>-<task>-retry if exist
      - fix and replace agents report
      <accept, create_report_file and finish_hook>
    - instruct agent to load mandatory_skills and validate it's work against the skills process
    - increase retries + 1
    <reject and finish_hook>
  - send your answer and findings to the agent that started you and finish_hook


# hooks/evaluate_agent_report.llmtml
<Hook Name>
  - evaluate agent report
<hook description>
  - Runs after agents send message, it starts a reviewer agent that identifies and evaluates reports messages, if report it's compliant with human language, it accepts it. if it doesn't, it rejects it and runs a skill validation protocol
<load path, task, date, reviewer, director from llmtml/concepts.md>
<load agent_manager from shared_folder_path/concepts.md>
<load create_report_file, accept, reject, finish_hook from llmtml/actions.md>
<load validate_skills_process from shared_folder_path/processes>
<validate_skills_process if the answer to the following question "is this a report_message?" is true and you're not a reviewer>
<accept, create_report_file and finish_hook if not report_message or reviewer>
```
