# Description doc for AITML/LLMTML language

instructions and Information act as xml labels, you want to keep them short and ensure they describe the action to take as simple as possible.
There's many ways to structure the code the most common is html/xml tags approach

## Example:

```
<SKill Name>
  My Skill
</Skill Name>
```

The advantage of llms is that they don't need a specific markup language, you can be as specific and as vague as you want or need
You are free to build any type of format too, which mean you can even play with python like synthax

```
<Skill Information>
  <Name>
     My Skill
  <Description>
     A cool skill that does something cooler
```
The main thing is to build the system in a "pseudo code" way, which mean, design and architect the system, run the process manually with the design, then test it with the model
You can build test suite that run agents through the process with easy or small tasks such that you don't lose too many tokens
You can also use your real work as test for the system and optimize as you find gaps and issues, both approach have use cases, it'll depend on the context

## Use any format, standard or paradigm
You can use make the systems with rails like format, elixir like format, basically use your favorite language approach with xml like tags
You can also build systems with OOP, functional, use apttern matching to drive the llm
below is a example program written in llmtml that runs a hook that validates agents report and, given a series of conditions, accept or rejects them

## Example:

```
<hook description>
  Runs after agents send message, it starts a reviewer agent that identifies and evaluates reports messages, if report it's compliant with human language, it accepts it. if it doesn't, it rejects it and runs a skill validation protocol
<define report message>
  a message that explains or describes relevant progress towards a relevant milestone in a given task, usually submitted to other agents in the chain
<define example of good reason to skip steps from process>
  1 step is preliminar work, and that work is already done.All steps ahve been done and we're just dealing with QA edits
<define AI SLOP>
  text that uses writting patterns commonly associated with AI/LLMs. At our system level, it means that a given text received a score of < 90 from the reviewer
<define mandatory_skills>
  processes and skills configured to load by all agents in addition to the skills assigned to the agent by the manager and/or skills.
  For example, if an agent was assigned an animation task, it'll have skills like animation, drawing, in addition to human language, in-your-words and any other skill assigned by managers and the claude config.

<validate skills process>
</validate skills process>
  
<if "is this a report message?" is true and you're not a reviewer>
  retries = load <date>-<task>-retry file inside <path>, create file if it doesn't exist with 0
  <start reviewer agent>
    <is this retries > 3>
      <delete <date>-<task>-retry if exist>
      <report issues to manager and prompt him to deal with the problematic agent>
      <reject and finish hook>
    <answer question: Are mandatory_skills loaded? and did you follow the process strictly from mandatory_skills?>
      <if yes>
        <delete <date>-<task>-retry if exist>
        <accept and finish hook>
      <if no>
        <if the only skill that failed is language, which mean text is AI SLOP>
          <instruct agent to reload communication skill follow strictly>
          <delete <date>-<task>-retry if exist>
          <if report was already sent>
            <accept report and finish hook>
          <fix and replace agents report>
          <send agent report and finish hook>
        <if mandatory skills other than language failed, answer question: why?>
          <has good_reason?>
            <if yes>
              <delete <date>-<task>-retry if exist>
              <if report was already sent>
                <accept report and finish hook>
              <fix and replace agents report>
              <send agent report and finish hook>
            <if not>
              <reject>
              <instruct agent to load mandatory_skills and validate it's work against the skills process>
              <increase retries + 1 and finish hook>

```

## We can refactor the code to share info across many hooks or skills

## Example:

```
# path/shared_folder_path/definitions.md

<define report message>
  a message that explains or describes relevant progress towards a relevant milestone in a given task, usually submitted to other agents in the chain
<define example of good reason to skip steps from process>
  1 step is preliminar work, and that work is already done.All steps ahve been done and we're just dealing with QA edits
<define AI SLOP>
  text that uses writting patterns commonly associated with AI/LLMs. At our system level, it means that a given text received a score of < 90 from the reviewer
<define mandatory_skills>
  processes and skills configured to load by all agents in addition to the skills assigned to the agent by the manager and/or skills.
  For example, if an agent was assigned an animation task, it'll have skills like animation, drawing, in addition to human language, in-your-words and any other skill assigned by managers and the claude config.



# path/shared_folder_path/processes/validate_skills_process.llmtml
<Process Name>
  Validate Skills Processes
<Process description>
  Validates that mandatory and assigned skills were loaded and strictly followed by a given Agent.
<load definitions from shared_folder_path/definitions.md>
   report message, example of good reason to skip steps from process as good_reason, AI SLOP, mandatory_skills
   
<process>
  retries = load <date>-<task>-retry file inside <path>, create file if it doesn't exist with 0
  <start reviewer agent>
    <is this retries > 3>
      <delete <date>-<task>-retry if exist>
      <report issues to manager and prompt him to deal with the problematic agent>
      <reject and finish hook>
    <answer question: Are mandatory_skills loaded? and did you follow the process strictly from mandatory_skills?>
      <if answer is yes>
        <delete <date>-<task>-retry if exist>
        <accept report and finish hook>
      <if answer is no>
        <if the only skill that failed is language, which mean text is AI SLOP>
          <instruct agent to reload communication skill follow strictly>
          <delete <date>-<task>-retry if exist>
          <if report was already sent>
            <accept report and finish hook>
          <fix and replace agents report>
          <send agent report and finish hook>
        <if mandatory skills other than language failed, answer question: why?>
          <has good_reason?>
            <if yes>
              <delete <date>-<task>-retry if exist>
              <if report was already sent>
                <accept report and finish hook>
              <fix and replace agents report>
              <send agent report and finish hook>
            <if not>
              <reject>
              <instruct agent to load mandatory_skills and validate it's work against the skills process>
              <increase retries + 1 and finish hook>
        

# path/evaluate_agent_report.llmtml
<Hook Name>
  evaluate agent report
<hook description>
  Runs after agents send message, it starts a reviewer agent that identifies and evaluates reports messages, if report it's compliant with human language, it accepts it. if it doesn't, it rejects it and runs a skill validation protocol

<load process from shared_folder_path/processes>
  validate_skills_process

<if "is this a report message?" is true and you're not a reviewer>
  <validate_skills_process>
<if not report message or reviewer>
  <accept and finish hook>
```


These are the gaps I found, in the order the hook runs.

2. Past three tries the hook finishes with no verdict, and that is a gap only when we hook before sending. The message is waiting, and the agent can't tell whether it goes through or is held back.
3. The counter that never clears on an accept is a gap of the slow kind. Each run is right, and the wrong result only shows up later, when an agent whose earlier reports passed is sent to the manager.
4. Slop that is fixed without a word to the agent is how you designed it, and I shouldn't have listed it. The hook does what it says there.