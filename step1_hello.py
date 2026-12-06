# Load the API key from the .env file, so it never appears in the code.
from dotenv import load_dotenv
load_dotenv()

# LangChain's connector for Claude.
from langchain_anthropic import ChatAnthropic

# Create the connection to Claude.
llm = ChatAnthropic(model="claude-sonnet-5-5")

# Send a question and wait for the reply.
response = llm.invoke("In one sentence, what is a three-way match in accounts payable?")

# Print just the text of the reply.
print(response.content)
