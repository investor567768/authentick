"""Railway entry point: start the public check API, then the ASI:One agent."""
from web_api import start_api
import agent

if __name__ == "__main__":
    start_api()
    agent.main()
