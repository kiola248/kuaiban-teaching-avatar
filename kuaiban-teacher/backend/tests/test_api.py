import unittest
from unittest.mock import patch
from backend.app import app
class TeachingAPITest(unittest.TestCase):
 def setUp(self):
  self.client=app.test_client()
  model_setting=patch('backend.config.KNOWLEDGE_USE_MODEL',False)
  model_setting.start();self.addCleanup(model_setting.stop)
 def test_three_audiences_keep_sources_and_change_explanation(self):
  answers=[]
  for audience in ("child","general","professional"):
   response=self.client.post('/api/teaching/ask',json={"question":"小板由哪些部分组成？","audience":audience,"conversation_id":"test"})
   self.assertEqual(response.status_code,200)
   result=response.get_json();self.assertEqual(result['conversation_id'],'test')
   self.assertEqual(result['sources'][0]['entry_id'],'kb_xiaoban_structure_001');self.assertEqual(result['provider'],'knowledge');self.assertEqual(result['mode'],'extractive');answers.append(result['answer'])
  self.assertEqual(len(set(answers)),3)
 def test_unknown_question_does_not_invent_citations(self):
  result=self.client.post('/api/teaching/ask',json={"question":"明天的天气如何"}).get_json()
  self.assertEqual(result['sources'],[]);self.assertEqual(result['action_ids'],[])
 def test_real_sources_match_approved_originals(self):
  from backend.adapters.knowledge import local_modules
  core,_=local_modules()
  originals={entry['id']:entry for entry in core.load_knowledge() if entry['source_status']=='approved'}
  result=self.client.post('/api/teaching/ask',json={"question":"小板由哪些部分组成？"}).get_json()
  for source in result['sources']:
   original=originals[source['entry_id']]
   self.assertEqual(source['excerpt'],original['content'])
   self.assertEqual(source['source_title'],original['source']['title'])
   self.assertEqual(source['author'],original['source'].get('author',''))
   self.assertEqual(source['source_status'],'approved')
 def test_pending_entries_are_not_indexed(self):
  from backend.adapters.knowledge import local_modules
  core,_=local_modules()
  self.client.post('/api/teaching/ask',json={"question":"小板结构"})
  approved={entry['id'] for entry in core.load_knowledge() if entry['source_status']=='approved'}
  self.assertEqual({doc['id'] for doc in core.load_index()['docs']},approved)
 def test_sensitive_historical_question_has_no_sources(self):
  result=self.client.post('/api/teaching/ask',json={"question":"王派快板的师承年代和非遗等级是什么？"}).get_json()
  self.assertTrue(result['boundary']);self.assertEqual(result['sources'],[])
 def test_model_failure_does_not_leak_provider_details(self):
  from backend.adapters.knowledge import local_modules
  _,clients=local_modules()
  with patch('backend.config.KNOWLEDGE_USE_MODEL',True),patch.object(clients.DeepSeekClient,'available',return_value=True),patch.object(clients.DeepSeekClient,'chat',side_effect=RuntimeError('private-provider-detail')):
   result=self.client.post('/api/teaching/ask',json={"question":"小板结构"}).get_json()
  self.assertEqual(result['mode'],'extractive');self.assertTrue(result['notice'])
  self.assertNotIn('private-provider-detail',str(result))
 def test_validation(self):
  for data in ({"question":""},{"question":"x"*501},{"question":"握持","audience":"wrong"},{"question":"握持","audience":[]}):
   self.assertEqual(self.client.post('/api/teaching/ask',json=data).status_code,400)
  self.assertEqual(self.client.post('/api/teaching/ask',data='invalid',content_type='application/json').status_code,400)
 def test_speech_default_and_failure_preserve_readable_answer(self):
  with patch('backend.config.VOXCPM2_API_URL',''):
   result=self.client.post('/api/speech/synthesize',json={"text":"你好"}).get_json()
   self.assertEqual(result['provider'],'browser');self.assertIsNone(result['audio_url'])
  with patch('backend.config.VOXCPM2_API_URL','http://example.invalid'),patch('backend.services.speech.synthesize',side_effect=RuntimeError()):
   self.assertEqual(self.client.post('/api/speech/synthesize',json={"text":"你好"}).status_code,502)
 def test_media_supports_seeking_and_blocks_unknown_paths(self):
  actions=self.client.get('/api/actions').get_json()['actions'];self.assertEqual(len(actions),3)
  for action in actions:
   response=self.client.get(action['url'],headers={'Range':'bytes=0-99'})
   self.assertEqual(response.status_code,206);self.assertEqual(len(response.data),100);response.close()
  self.assertEqual(self.client.get('/media/config.py').status_code,404)
  response=self.client.get('/media/voice.wav',headers={'Range':'bytes=0-99'});self.assertEqual(response.status_code,206);response.close()
 def test_remote_knowledge_errors_are_explicit(self):
  with patch('backend.config.KNOWLEDGE_API_URL','http://example.invalid'),patch('backend.services.teaching.ask_remote',side_effect=RuntimeError()):
   self.assertEqual(self.client.post('/api/teaching/ask',json={"question":"快板"}).status_code,502)
 def test_existing_knowledge_contract(self):
  import io,json
  from backend.adapters.knowledge import ask_remote
  response=io.BytesIO(json.dumps({"answer":"回答","sources":[{"id":"KB1","title":"握持","source_title":"原始资料","timecode":"00:12"}],"action_ids":[]}).encode())
  with patch('backend.adapters.knowledge.urlopen',return_value=response) as call:
   result=ask_remote('http://localhost:8765','如何握持','professional')
   sent=json.loads(call.call_args.args[0].data)
   self.assertEqual(sent['audience'],'professional');self.assertEqual(sent['message'],'如何握持')
   self.assertEqual(result['sources'][0]['locator'],'00:12')
 def test_gaussian_is_not_falsely_enabled(self):
  result=self.client.get('/api/avatar/manifest').get_json()
  self.assertEqual(result['renderer'],'video');self.assertFalse(result['gaussian']['enabled'])
 def test_followup_keeps_evidence_from_previous_question(self):
  result=self.client.post('/api/teaching/ask',json={"question":"刚才那个再讲一遍","history":["小板由哪些部分组成？"]}).get_json()
  self.assertTrue(result['inherited']);self.assertFalse(result['boundary']);self.assertTrue(result['sources'])
 def test_invalid_context_is_rejected(self):
  for history in ('text',[{}],['x']*6):
   self.assertEqual(self.client.post('/api/teaching/ask',json={"question":"小板","history":history}).status_code,400)
  self.assertEqual(self.client.post('/api/teaching/ask',json={"question":"小板","conversation_id":{}}).status_code,400)
 def test_app_factory_and_request_diagnostics(self):
  from backend.app import create_app
  one=create_app({'TESTING':True});two=create_app({'TESTING':True})
  self.assertIsNot(one,two)
  response=one.test_client().get('/api/unknown')
  self.assertEqual(response.status_code,404);self.assertTrue(response.is_json)
  self.assertIn('X-Request-ID',response.headers);self.assertEqual(response.headers['Cache-Control'],'no-store')
 def test_local_only_even_if_legacy_flag_enabled(self):
  from backend.adapters.knowledge import local_modules
  _,clients=local_modules()
  with patch('backend.config.KNOWLEDGE_USE_MODEL',True),patch.object(clients.DeepSeekClient,'chat') as chat:
   for q in ['小板有几片？','小板一共有多少块竹板？','节子有几块？','请用通俗易懂的语言告诉我，小板是由几片竹板组成的？']:
    result=self.client.post('/api/teaching/ask',json={'question':q}).get_json()
    self.assertIn('五片',result['answer'])
   chat.assert_not_called()
   health=self.client.get('/api/health')
   self.assertEqual(health.status_code,200)
   self.assertFalse(health.get_json()['knowledge_status']['model_available'])
 def test_board_followup(self):
  result=self.client.post('/api/teaching/ask',json={'question':'大板呢？','history':['节子有几块？']}).get_json()
  self.assertTrue(result['inherited'])
  self.assertIn('两片',result['answer'])
 def test_pending_questions(self):
  from backend.adapters.knowledge import local_modules
  for item in local_modules()[0].load_knowledge():
   if item['source_status']=='pending':
    for question in item.get('questions',[]):
     result=self.client.post('/api/teaching/ask',json={'question':question}).get_json()
     self.assertTrue(result['boundary'],question)
     self.assertFalse(result['sources'])
if __name__=='__main__': unittest.main()
