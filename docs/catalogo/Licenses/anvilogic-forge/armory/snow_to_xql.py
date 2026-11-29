"""Read-only translation of a restricted grammar from Anvilogic's Snowflake detections."""
import json
import re

HEADER = re.compile(r"\s*select\s+\*\s+from\s+(awscloudtrail|crowdstrikefdr_process)\s+where\s+event_time\s*>\s*dateadd\(hour,\s*-2,\s*sysdate\(\)\)\s*and\s*", re.I)
TOKEN = re.compile(r"\s*(?:('[^'\\]*(?:''[^'\\]*)*')|([A-Za-z_][A-Za-z0-9_]*)|([(),=]))")
AWS = {"event_name":"eventName", "event_type":"eventType", "event_source":"eventSource", "region":"awsRegion", "identity_type":'json_extract_scalar(userIdentity, "$.type")'}
FDR = {"process_name":"action_process_image_name","process":"action_process_image_command_line","process_path":"action_process_image_path"}
PLATFORMS = {"Win":"WINDOWS","Mac":"MAC","Lin":"LINUX"}
LITERAL = json.dumps

class Unsupported(ValueError):
    pass

def tokens(text):
    result = []
    pos = 0
    text = text.strip()
    while pos < len(text):
        m = TOKEN.match(text,pos)
        if not m: raise Unsupported("Operador, escape de literal SQL ou construção fora do perfil.")
        result.append(next(v for v in m.groups() if v is not None))
        pos=m.end()
    return result

class Where:
    def __init__(self, expr, isaws):
        self.items = tokens(expr)
        self.pos = 0
        self.isaws = isaws

    def peek(self): return self.items[self.pos].lower() if self.pos < len(self.items) else ''

    def next(self):
        if self.pos >= len(self.items): raise Unsupported("Expressão SQL incompleta.")
        self.pos += 1
        return self.items[self.pos-1]

    def need(self, token):
        if self.next().lower() != token: raise Unsupported("Sintaxe SQL não mapeada.")

    def literal(self):
        v=self.next()
        if not v.startswith("'"): raise Unsupported("Expressão dinâmica em vez de literal SQL.")
        return v[1:-1].replace("''","'")

    def expr(self,depth=0):
        parts=[self.conjunction(depth)]
        while self.peek()=='or':
            if depth==0:raise Unsupported("OR no nível da janela temporal exige preservar precedência SQL.")
            self.next()
            parts.append(self.conjunction(depth))
        return parts[0] if len(parts)==1 else '('+' or '.join(parts)+')'

    def conjunction(self,depth):
        parts=[self.atom(depth)]
        while self.peek()=='and':
            self.next()
            parts.append(self.atom(depth))
        return parts[0] if len(parts)==1 else '('+' and '.join(parts)+')'

    def atom(self,depth):
        if self.peek()=='(':
            self.next()
            val=self.expr(depth+1)
            self.need(')')
            return val
        name=self.next().lower()
        if name=='regexp_like':
            self.need('(')
            regfield=self.next().lower()
            field=(AWS if self.isaws else FDR).get(regfield)
            if not field or regfield=='process_path':raise Unsupported("Campo de regexp_like sem mapeamento verificado.")
            self.need(','); pattern=self.literal()
            self.need(','); flag=self.literal()
            self.need(')')
            allowed=re.sub(r"\[\^?(?:a-z|0-9|A-Z|A-Za-z|a-zA-Z|A-Za-z0-9)\]","x",pattern)
            if flag not in ('i','c') or not re.fullmatch(r"[ A-Za-z0-9._@:%=;,/()|+*?^-]+",allowed) or '(?' in pattern or re.search(r"[?+*]{2}",pattern):raise Unsupported("Expressão regular fora da interseção POSIX / RE2 validada.")
            try: re.compile(pattern)
            except re.error: raise Unsupported("Expressão regular inválida.")
            return field+' ~= '+LITERAL(('(?i)' if flag=='i' else '')+'^(?:'+pattern+')$')
        if name=='event_platform' and not self.isaws:
            op=self.next().lower(); value=self.literal()
            if op not in ('=','ilike') or (op=='=' and '%' in value):raise Unsupported("Filtro de plataforma fora do domínio conhecido.")
            label=value.strip('%')
            if label not in PLATFORMS or value not in [label,'%'+label+'%']:raise Unsupported("Plataforma não mapeada.")
            return "agent_os_type = ENUM.AGENT_OS_"+PLATFORMS[label]
        field=(AWS if self.isaws else FDR).get(name)
        if field is None:raise Unsupported("Campo ou função sem contrato comprovado: "+name)
        op=self.next().lower()
        if op=='is':
            self.need('not')
            self.need('null')
            return field+' != null'
        if op=='in':
            self.need('('); items=[self.literal()]
            while self.peek()==',':
                self.next();items.append(self.literal())
            self.need(')')
            return field+" in ("+', '.join(map(LITERAL,items))+")"
        if op not in ['=','ilike']:raise Unsupported("Operador SQL não mapeado: "+op)
        value=self.literal()
        if name=='process_path' and (op=='=' or not value.startswith('%') or re.search(r'[/:\\]',value)):
            raise Unsupported("O prefixo/caminho do volume pode diferir entre FDR e Cortex.")
        if op=='=':return field+' = '+LITERAL(value)
        if not value.isascii():raise Unsupported("ILIKE com caracteres não ASCII exige validação de collation.")
        if not any(c in value for c in '%_'):return 'lowercase('+field+') = '+LITERAL(value.lower())
        reg=''.join('.*' if c=='%' else '.' if c=='_' else '\\'+c if c in '.^$*+?()[]{}|' else c for c in value)
        return field+' ~= '+LITERAL('(?is)^'+reg+'$')

def convert(source,meta,logic):
    if str(meta.get('logic_format','')).lower()!='snowflake':return '', 'A regra usa macros e campos do modelo SPL da fonte.'
    m=HEADER.match(logic or '')
    if not m:return '', 'Dataset, janela temporal ou SQL fora dos perfis CloudTrail e criação de processo.'
    isaws=m.group(1).lower()=='awscloudtrail'
    try:
        parser=Where(logic[m.end():],isaws)
        expr=parser.expr()
        if parser.peek():raise Unsupported("Estágios ou cláusulas adicionais sem equivalência validada.")
    except Unsupported as e:return '',str(e)
    q='config case_sensitive = true timeframe = 2h\n| dataset = '+('amazon_aws_raw' if isaws else 'xdr_data')
    if isaws:q+='\n| filter eventVersion != null and eventName != null'
    else:q+='\n| filter event_type = ENUM.PROCESS and event_sub_type = ENUM.PROCESS_START'
    q+='\n| filter to_epoch(_time, "MILLIS") > subtract(to_epoch(current_time(), "MILLIS"), 7200000)\n| filter '+expr
    reason=('CloudTrail AWS em amazon_aws_raw, com _time = eventTime e campos originais em camelCase.' if isaws else 'Adaptação de criação de processo FDR para Cortex EDR. Homologar equivalência de coleta de imagem, argumentos e população de endpoints.')+' Janela móvel original de duas horas.'
    return q,reason
