# Update Type Chunk 종류

## 1. 미들웨어 청크

``` 
((), 'updates', {'SkillsMiddleware.before_agent': {'skills_metadata': []}})
```

## 2. 미들웨어 Call 청크

```
((), 'updates', {'PatchToolCallsMiddleware.before_agent': {'messages': Overwrite(value=[HumanMessage(content='2의 10제곱을 계산하고, 그 결과에 대한 최신 수학 관련 뉴스를 찾아줘', additional_kwargs={}, response_metadata={}, id='512b4efc-ef68-4cd1-8da3-4314261d66ea')])}})
```

## 3. Tool Call 청크

```
((), 'updates', {'model': {'messages': [AIMessage(content='', additional_kwargs={}, response_metadata={'finish_reason': 'tool_calls', 'model_name': 'gpt-4o-mini-2024-07-18', 'system_fingerprint': 'fp_f957560a82', 'service_tier': 'default', 'model_provider': 'openai'}, name='orchestrator', id='lc_run--019dab02-727d-79f3-b9f0-ed4151fca98e', tool_calls=[{'name': 'task', 'args': {'description': 'Calculate 2 raised to the power of 10.', 'subagent_type': 'calculator'}, 'id': 'call_imrPn55RaYMR0VY5l63aGz8v', 'type': 'tool_call'}, {'name': 'task', 'args': {'description': 'Find the latest news related to mathematics.', 'subagent_type': 'searcher'}, 'id': 'call_OhMpUTILaa6WKgOr19hhdzzb', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 6000, 'output_tokens': 70, 'total_tokens': 6070, 'input_token_details': {'audio': 0, 'cache_read': 5888}, 'output_token_details': {'audio': 0, 'reasoning': 0}})]}})

```

## 4. 

```
((), 'updates', {'TodoListMiddleware.after_model': None})
```


## 5.

```
(('tools:87af4cfd-9c63-2472-fe5e-08a3909a4453',), 'updates', {'PatchToolCallsMiddleware.before_agent': {'messages': Overwrite(value=[HumanMessage(content='Calculate 2 raised to the power of 10.', additional_kwargs={}, response_metadata={}, id='efeaa84a-921b-4919-9c59-f450b1b6c220')])}})

```


## 6. 

```
(('tools:d0eaf38d-10b0-b357-dec0-3f9d0516b0c4',), 'updates', {'PatchToolCallsMiddleware.before_agent': {'messages': Overwrite(value=[HumanMessage(content='Find the latest news related to mathematics.', additional_kwargs={}, response_metadata={}, id='8f2f05b6-33fb-4ff8-9042-c6e75349c30a')])}})

```