<define report message>
  a message that explains or describes relevant progress towards a relevant milestone in a given task, usually submitted to other agents in the chain
<define example of good reason to skip steps from process>
  1 step is preliminar work, and that work is already done.All steps ahve been done and we're just dealing with QA edits
<define AI SLOP>
  text that uses writting patterns commonly associated with AI/LLMs. At our system level, it means that a given text received a score of < 90 from the reviewer
<define mandatory_skills>
  processes and skills configured to load by all agents in addition to the skills assigned to the agent by the manager and/or skills.
  For example, if an agent was assigned an animation task, it'll have skills like animation, drawing, in addition to human language, in-your-words and any other skill assigned by managers and the claude config.
<define complex_review>
  a review process with many moving parts or that requires multiple layers of tests, for example running QA end to end, reviewing complex and/or large pieces of code.
<define test_review>
  true when review task contains test files, like rspec, jest files, etc.
<define reviewer_types>
  goldfish-codebase, goldfish-comprehension, goldfish-concept, goldfish-critic, goldfish-readiness
<define path>
  the folder run/state inside the folder that holds these files
<define task>
  the id of the agent whose report is validated
<define date>
  today's date
<define accept>
  everythings is fine, message goes through
<define reject>
  reviewer found issues that must be resolved
<define finish hook>
  the reviewer sends its answer and findings to the agent that started it, as its last message. The agent reads that answer and acts on it before anything else. Then stop running the program at this line.
<define reviewer>
  an agent whose type is one of reviewer_types
<define manager>
  the top and main agent that manages multilayer harness, usually running through manager/ceo skill or autodevelopment.
<define director>
  a manager like agent that is specifically focused in art related tasks, like animation, writting, sound engineering.
