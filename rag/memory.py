import streamlit as st

class ChatMemory:
    @staticmethod
    def initialize_session_state():
        """Initializes chat memory key in Streamlit session state if missing."""
        if "chat_history" not in st.session_state:
            st.session_state["chat_history"] = []

    @staticmethod
    def get_history(limit: int = 5) -> list[dict]:
        """
        Retrieves the last `limit` chat turns from session state.
        Each turn is represented as: {"role": "user"|"assistant", "content": str}
        """
        ChatMemory.initialize_session_state()
        # Each turn has 2 messages (user & assistant)
        # Limit is in turns, so we take 2 * limit messages from the end
        return st.session_state["chat_history"][-(limit * 2):]

    @staticmethod
    def add_message(role: str, content: str):
        """Adds a message to the conversation history."""
        ChatMemory.initialize_session_state()
        if role in ("user", "assistant"):
            st.session_state["chat_history"].append({
                "role": role,
                "content": content
            })

    @staticmethod
    def format_history_for_prompt(limit: int = 5) -> str:
        """Formats the sliding window history as a clean string for LLM context injection."""
        history = ChatMemory.get_history(limit)
        if not history:
            return "No previous conversation history."
            
        formatted = []
        for msg in history:
            role_label = "User" if msg["role"] == "user" else "Assistant"
            formatted.append(f"{role_label}: {msg['content']}")
            
        return "\n".join(formatted)

    @staticmethod
    def clear():
        """Clears the chat memory from session state."""
        st.session_state["chat_history"] = []
