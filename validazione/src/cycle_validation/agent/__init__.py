"""Il modello: una richiesta, un esito.

- `session.py`: la porta (`AgentSession`) e i tipi di richiesta ed esito;
- `direct_session.py`: la chiamata a Bedrock con boto3, con gli strumenti Read e Grep;
- `tool_policy.py`: le regole degli strumenti (solo i file ammessi, lettura a paragrafo);
- `runner.py`: tante sessioni in parallelo, con nuovi tentativi e tempo massimo;
- `prompt.py`: i messaggi e gli schemi delle risposte (operazione, lingue);
- `factory.py`: la sessione da usare.
"""
