"""Provider-neutral Chat Completions client. No credential persistence or redirects."""
import json, time, urllib.request, urllib.error, urllib.parse

PROVIDERS={'deepseek':'https://api.deepseek.com','openai':'https://api.openai.com/v1'}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None

class ModelClient:
    def __init__(self,key=None,model='',provider='deepseek',base_url='',json_mode=True):
        if provider not in (*PROVIDERS,'compatible'):raise ValueError('Unknown model provider')
        self.provider=provider;self.base=PROVIDERS.get(provider,base_url.strip()).rstrip('/')
        try:u=urllib.parse.urlsplit(self.base);port=u.port
        except ValueError:raise ValueError('Invalid API base URL') from None
        local=u.hostname in ('127.0.0.1','localhost','::1')
        if not u.hostname or u.username or u.password or u.query or u.fragment or not (u.scheme=='https' or (local and u.scheme=='http')):
            raise ValueError('API base URL must use HTTPS (HTTP allowed only for loopback), without credentials, query or fragment')
        if u.path.rstrip('/').endswith(('/models','/chat/completions')):raise ValueError('Enter the API base URL, not an endpoint path')
        if not key and not (provider=='compatible' and local):raise ValueError('API key required for remote model providers')
        if key is not None and (not isinstance(key,str) or any(c.isspace() for c in key) or len(key)>4096):raise ValueError('Invalid API key format')
        if not isinstance(model,str) or len(model)>256 or any(c in model for c in '\r\n\t'):raise ValueError('Invalid model identifier')
        self._key=key;self.model=model.strip();self.calls=[];self.json_mode=bool(json_mode);self.opener=urllib.request.build_opener(NoRedirect())
    def clear(self):self._key=None
    def _request(self,path,payload=None,timeout=100):
        headers={'Accept':'application/json'}
        if self._key:headers['Authorization']='Bearer '+self._key
        if payload is not None:headers['Content-Type']='application/json'
        try:
            req=urllib.request.Request(self.base+path,data=None if payload is None else json.dumps(payload,ensure_ascii=False).encode(),headers=headers,method='GET' if payload is None else 'POST')
            with self.opener.open(req,timeout=timeout) as response:
                raw=response.read(16_000_001)
                if len(raw)>16_000_000:raise ValueError('API response too large')
                return json.loads(raw)
        except urllib.error.HTTPError as e:raise RuntimeError(f'Model API HTTP {e.code}'+(' (redirect blocked)' if 300<=e.code<400 else '')) from None
        except (ValueError,TypeError):raise ValueError('Model API returned invalid JSON or oversized response') from None
        except Exception as e:raise RuntimeError('Model API request failed: '+type(e).__name__) from None
    def models(self):
        raw=self._request('/models',timeout=20)
        if not isinstance(raw,dict) or not isinstance(raw.get('data'),list):raise ValueError('API /models did not return a compatible data list; enter model ID manually')
        items={}
        for x in raw['data'][:3000]:
            if not isinstance(x,dict):continue
            mid=x.get('id');modes=x.get('output_modalities')
            if not isinstance(mid,str) or not mid or len(mid)>256 or any(c.isspace() for c in mid) or (isinstance(modes,list) and 'text' not in modes):continue
            if self._key and self._key in mid:continue
            v=x.get('name',mid);name=v if isinstance(v,str) and len(v)<=120 and not(self._key and self._key in v) else mid
            items[mid]={'id':mid,'name':name}
        return sorted(items.values(),key=lambda x:x['id'])
    def ask(self,system,content,tag,max_tokens=9500):
        if not self.model:raise ValueError('Select a model identifier first')
        payload={'model':self.model,'messages':[{'role':'system','content':system},{'role':'user','content':json.dumps(content,ensure_ascii=False)}]}
        if self.provider=='deepseek':payload.update(thinking={'type':'disabled'},temperature=0.0,max_tokens=max_tokens)
        elif self.provider=='openai':payload['max_completion_tokens']=max_tokens
        else:payload['max_tokens']=max_tokens
        if self.json_mode:payload['response_format']={'type':'json_object'}
        start=time.perf_counter();raw=self._request('/chat/completions',payload)
        try:
            choice=raw['choices'][0];data=choice['message'].get('content','');finish=choice.get('finish_reason','');model=raw.get('model',self.model);request_id=raw.get('id');usage=raw.get('usage',{})
            if not isinstance(model,str) or self._key and self._key in model:model=self.model
            if not isinstance(request_id,str) or self._key and self._key in request_id:request_id=None
            def safe_usage(v):
                if not isinstance(v,dict):return {}
                allowed={'prompt_tokens','completion_tokens','total_tokens','prompt_tokens_details','completion_tokens_details','prompt_cache_hit_tokens','prompt_cache_miss_tokens','cached_tokens','reasoning_tokens','audio_tokens','accepted_prediction_tokens','rejected_prediction_tokens'}
                return {k:(safe_usage(a) if isinstance(a,dict) else a) for k,a in v.items() if k in allowed and (type(a) in (int,float) or isinstance(a,dict))}
            usage=safe_usage(usage)
            self.calls.append({'tag':tag,'model':model,'request_id':request_id,'usage':usage,'finish_reason':finish if isinstance(finish,str) and len(finish)<48 and not(self._key and self._key in finish) else '', 'seconds':round(time.perf_counter()-start,3)})
            clean=data.strip()
            if not self.json_mode and clean.startswith('```'):
                clean=clean.split('\n',1)[-1].rsplit('```',1)[0].strip()
            obj=json.loads(clean)
            if not isinstance(obj,dict):raise ValueError('Expected JSON object')
            return obj
        except (KeyError,IndexError,TypeError,ValueError,AttributeError):raise ValueError('Model returned blank or invalid JSON object') from None
    def test(self):
        ans=self.ask('Return exactly a JSON object containing "ok": true. No other content.',{'test':'connection'},'connection-check',max_tokens=256)
        if ans.get('ok') is not True:raise ValueError('Model responded but failed the JSON contract')
        return {'ok':True,'model':self.calls[-1]['model'],'seconds':self.calls[-1]['seconds']}

class DeepSeek(ModelClient):
    """Backward-compatible CLI/experiment adapter; original saved results are unchanged."""
    def __init__(self,key,model='deepseek-flash'):
        super().__init__(key,model,'deepseek')
