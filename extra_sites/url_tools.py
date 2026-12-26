"""URLエンコード/デコードとURLの仕組み。
規約: META と build(page, write) を持つ。出力は docs/url-tools/ 配下。"""
import html
import re
from urllib.parse import quote, unquote

META = dict(slug="url-tools", name="URLエンコード・デコードとURLの仕組み",
            desc="ブラウザの中だけでURLのパーセントエンコード/デコード、URLの分解、クエリ文字列の読み取りができる無料ツールと、URLの仕組みの解説")
SITE = dict(name=META["name"], home="index.html")
NAV = [("エンコード", "encode.html"), ("デコード", "decode.html"), ("URL分解", "parse.html"), ("クエリ読み取り", "query.html"),
       ("URLの仕組み", "structure.html"), ("予約文字", "reserved.html"), ("文字化け", "garbled.html"), ("用語", "terms.html"), ("FAQ", "faq.html")]
DISC = ("本サイトの結果は概算・目安です。URLの扱いは、ブラウザ・サーバー・各サービスの実装で細部が異なることがあります。"
        "実際の仕様や運用ルールは、公式の仕様書や各サービスの案内で確認してください。"
        "変換も分解も、ブラウザの中だけで行われ、入力した内容は送信されません。")


def esc(s):
    return html.escape(s, quote=True)


# ---- Python側の基準実装(ブラウザ側JSと一致することを node で確認する) ----
SAFE_COMPONENT = "-_.!~*'()"
SAFE_URI = ";/?:@&=+$,-_.!~*'()#"


def encode_component(s):
    """encodeURIComponent と同じ範囲(英数字と -_.!~*'() 以外をUTF-8のパーセント表記に)。"""
    return quote(s, safe=SAFE_COMPONENT)


def encode_uri(s):
    """encodeURI と同じ範囲(URLの区切りに使う記号も残す)。"""
    return quote(s, safe=SAFE_URI)


def decode_component(s):
    """不正な%表記があれば ValueError。"""
    if re.search(r"%(?![0-9A-Fa-f]{2})", s):
        raise ValueError("bad percent")
    return unquote(s, errors="strict")


def parse_query(q):
    """'a=1&b=%E3%81%82&c' → [(キー,値),...]。+は空白、最初の=で分割、空の部分は無視。"""
    out = []
    if q.startswith("?"):
        q = q[1:]
    for part in q.split("&"):
        if part == "":
            continue
        i = part.find("=")
        k, v = (part, "") if i < 0 else (part[:i], part[i + 1:])
        out.append((decode_component(k.replace("+", " ")), decode_component(v.replace("+", " "))))
    return out


URL_RE = re.compile(r"^([A-Za-z][A-Za-z0-9+.\-]*):(?://([^/?#]*))?([^?#]*)(\?[^#]*)?(#.*)?$")


def parse_url(u):
    """URLを scheme/userinfo/host/port/path/query/fragment に分ける。読めなければ None。"""
    m = URL_RE.match(u.strip())
    if not m:
        return None
    scheme, auth, path, query, frag = m.groups()
    userinfo = host = port = ""
    if auth is not None:
        a = auth
        if "@" in a:
            userinfo, a = a.rsplit("@", 1)
        pm = re.match(r"^(.*):([0-9]*)$", a)
        if pm and not a.endswith("]"):
            host, port = pm.group(1), pm.group(2)
        else:
            host = a
    return dict(scheme=scheme, userinfo=userinfo, host=host, port=port, path=path or "",
                query=(query or "")[1:], fragment=(frag or "")[1:])


# ---- ブラウザ側JS ----
CORE_JS = r"""
var SAFE_C="-_.!~*'()",SAFE_U=";/?:@&=+$,-_.!~*'()#";
function isAlnum(c){return /[A-Za-z0-9]/.test(c)}
function encodeWith(s,safe){var out='';for(var ch of s){if(ch.length===1&&(isAlnum(ch)||safe.indexOf(ch)>=0)){out+=ch}else{var cp=ch.codePointAt(0);if(cp>=0xD800&&cp<=0xDFFF){throw new Error('lone surrogate')}var bytes=new TextEncoder().encode(ch);for(var i=0;i<bytes.length;i++){out+='%'+('0'+bytes[i].toString(16).toUpperCase()).slice(-2)}}}return out}
function encodeComponent(s){return encodeWith(s,SAFE_C)}
function encodeUri(s){return encodeWith(s,SAFE_U)}
function decodeComponent(s){if(/%(?![0-9A-Fa-f]{2})/.test(s))throw new Error('bad percent');return decodeURIComponent(s)}
function parseQuery(q){var out=[];if(q.charAt(0)==='?')q=q.slice(1);var parts=q.split('&');
for(var i=0;i<parts.length;i++){var p=parts[i];if(p==='')continue;var j=p.indexOf('=');var k=j<0?p:p.slice(0,j),v=j<0?'':p.slice(j+1);
out.push([decodeComponent(k.replace(/\+/g,' ')),decodeComponent(v.replace(/\+/g,' '))])}return out}
var URL_RE=/^([A-Za-z][A-Za-z0-9+.\-]*):(?:\/\/([^\/?#]*))?([^?#]*)(\?[^#]*)?(#.*)?$/;
function parseUrl(u){var m=URL_RE.exec(u.trim());if(!m)return null;var auth=m[2],ui='',host='',port='';
if(auth!==undefined){var a=auth;var at=a.lastIndexOf('@');if(at>=0){ui=a.slice(0,at);a=a.slice(at+1)}
var pm=/^(.*):([0-9]*)$/.exec(a);if(pm&&a.slice(-1)!==']'){host=pm[1];port=pm[2]}else{host=a}}
return {scheme:m[1],userinfo:ui,host:host,port:port,path:m[3]||'',query:(m[4]||'').slice(1),fragment:(m[5]||'').slice(1)}}
function $(id){return document.getElementById(id)}
function escHtml(t){return String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')}
if(typeof module!=='undefined')module.exports={encodeComponent:encodeComponent,encodeUri:encodeUri,decodeComponent:decodeComponent,parseQuery:parseQuery,parseUrl:parseUrl};
"""

ENC_JS = """
if(typeof document!=='undefined'){
function run(){var t=$('in').value;if(t===''){$('out').textContent='文字を入力してください';return}
try{var r=$('mode').value==='uri'?encodeUri(t):encodeComponent(t);
$('out').innerHTML='<pre>'+escHtml(r)+'</pre><p class="note">文字数: '+r.length+'(入力は'+t.length+'文字)</p>'}
catch(e){$('out').innerHTML='<p class="note">変換できませんでした(対になっていないサロゲート文字が含まれている可能性があります)。</p>'}}
$('btn').onclick=run;}
"""

DEC_JS = """
if(typeof document!=='undefined'){
function run(){var t=$('in').value;if(t===''){$('out').textContent='文字を入力してください';return}
try{var r=decodeComponent($('plus').checked?t.replace(/\\+/g,' '):t);
$('out').innerHTML='<pre>'+escHtml(r)+'</pre>'}
catch(e){$('out').innerHTML='<p class="note">デコードできませんでした。%のあとが16進数2桁になっていない、または文字コードがUTF-8ではない可能性があります。<a href="garbled.html">文字化けの原因</a>も見てください。</p>'}}
$('btn').onclick=run;}
"""

PARSE_JS = """
if(typeof document!=='undefined'){
function run(){var t=$('in').value;if(t.trim()===''){$('out').textContent='URLを入力してください';return}
var r=parseUrl(t);if(!r){$('out').innerHTML='<p class="note">URLとして分解できませんでした。「https://」のように、最初に「スキーム:」が必要です。</p>';return}
function row(n,v){return '<tr><th>'+n+'</th><td>'+(v===''?'<span class="note">(なし)</span>':'<code>'+escHtml(v)+'</code>')+'</td></tr>'}
$('out').innerHTML='<table>'+row('スキーム',r.scheme)+row('ユーザー情報',r.userinfo)+row('ホスト',r.host)+row('ポート',r.port)+row('パス',r.path)+row('クエリ',r.query)+row('フラグメント',r.fragment)+'</table>'}
$('btn').onclick=run;}
"""

QUERY_JS = """
if(typeof document!=='undefined'){
function run(){var t=$('in').value;if(t.trim()===''){$('out').textContent='クエリ文字列を入力してください';return}
var q=t.trim();var h=q.indexOf('#');if(h>=0)q=q.slice(0,h);var qi=q.indexOf('?');if(qi>=0)q=q.slice(qi+1);
try{var r=parseQuery(q);if(r.length===0){$('out').textContent='項目が見つかりませんでした';return}
var rows='';for(var i=0;i<r.length;i++){rows+='<tr><th>'+escHtml(r[i][0])+'</th><td>'+escHtml(r[i][1])+'</td></tr>'}
$('out').innerHTML='<p>'+r.length+'個の項目を読み取りました。</p><table><tr><th>キー</th><th>値</th></tr>'+rows+'</table>'}
catch(e){$('out').innerHTML='<p class="note">読み取れませんでした。%の表記が正しいか確認してください。</p>'}}
$('btn').onclick=run;}
"""


def script(extra):
    return f"<script>{CORE_JS}{extra}</script>"


STYLE = "<style>textarea{width:100%;min-height:7rem;font-family:ui-monospace,Menlo,Consolas,monospace}pre{white-space:pre-wrap;word-break:break-all;overflow:auto}</style>"


def build(page, write):
    slug = META["slug"]
    p = lambda path, title, desc, body: page(SITE, f"{slug}/{path}", title, desc, body, NAV, DISC)

    p("index.html", "URLエンコード・デコードとURLの仕組み",
      "URLのパーセントエンコード/デコード、URLの分解、クエリ文字列の読み取りをブラウザの中だけで行えます。URLの仕組みも解説します。",
      "<h1>URLエンコード・デコードとURLの仕組み</h1><p>日本語や記号を含むURLの変換、URLの各部分の確認、「?」以降の項目の読み取りを、ブラウザの中だけで行えるサイトです。入力は外部に送信されません。</p>"
      "<div class='card'><a href='encode.html'><strong>URLエンコード</strong></a><br>日本語や記号を、%と16進数の形に変換する</div>"
      "<div class='card'><a href='decode.html'><strong>URLデコード</strong></a><br>%で表された文字を、元の文字に戻す</div>"
      "<div class='card'><a href='parse.html'><strong>URL分解</strong></a><br>URLを、スキーム・ホスト・パスなどに分けて表示する</div>"
      "<div class='card'><a href='query.html'><strong>クエリ読み取り</strong></a><br>「?」以降の項目を、キーと値の表にする</div>"
      "<h2>解説</h2><ul class='links'><li><a href='structure.html'>URLの仕組み</a></li><li><a href='reserved.html'>予約文字と変換の早見表</a></li>"
      "<li><a href='garbled.html'>URLの文字化けと原因</a></li><li><a href='terms.html'>用語集</a></li><li><a href='faq.html'>よくある質問</a></li></ul>")

    p("encode.html", "URLエンコードツール|ブラウザ内で処理",
      "日本語・空白・記号を、URLで使える%表記(パーセントエンコーディング)に変換します。入力は送信されません。",
      "<h1>URLエンコード</h1><p>変換したい文字を入力してください。UTF-8の文字コードで、%と16進数2桁の並びに変換します。</p>" + STYLE
      + "<div class='card'><textarea id='in' aria-label='変換する文字'>検索 語句&a=b</textarea><br>"
      "<label>方式 <select id='mode'><option value='comp'>部品用(区切り記号も変換する)</option><option value='uri'>URL全体用(区切り記号は残す)</option></select></label><br><br>"
      "<button id='btn'>変換する</button></div><div id='out' class='card'></div>"
      "<h2>方式の選び方</h2><ul><li><strong>部品用</strong>: 検索語やパラメーターの値など、URLの一部に入れる文字に使う。<code>&amp;</code> <code>=</code> <code>?</code> <code>/</code> なども変換されるので、区切りと混ざらない</li>"
      "<li><strong>URL全体用</strong>: すでに組み立てたURL全体を渡すとき。区切りに使う記号は変換しない</li></ul>"
      "<p class='note'>空白は <code>%20</code> になります。フォームの送信形式では空白を <code>+</code> で表すこともあります(<a href='faq.html'>よくある質問</a>)。</p>"
      + script(ENC_JS))

    p("decode.html", "URLデコードツール|%表記を元の文字に",
      "%E3%81%82 のようなパーセントエンコーディングを、元の文字に戻します。+を空白として扱う指定もできます。",
      "<h1>URLデコード</h1><p>%表記を含む文字列を貼り付けてください。UTF-8の文字コードとして読み取ります。</p>" + STYLE
      + "<div class='card'><textarea id='in' aria-label='デコードする文字'>%E6%A4%9C%E7%B4%A2%20%E8%AA%9E%E5%8F%A5%26a%3Db</textarea><br>"
      "<label><input id='plus' type='checkbox'> + を空白として扱う(フォーム送信の形式)</label><br><br>"
      "<button id='btn'>戻す</button></div><div id='out' class='card'></div>"
      "<p class='note'>%のあとが16進数2桁でない場合や、UTF-8ではない文字コードで作られた%表記は、変換に失敗します。</p>"
      + script(DEC_JS))

    p("parse.html", "URL分解ツール|スキーム・ホスト・パス・クエリ",
      "URLを、スキーム・ユーザー情報・ホスト・ポート・パス・クエリ・フラグメントに分けて表示します。",
      "<h1>URL分解</h1><p>URLを貼り付けると、各部分に分けて表示します。</p>" + STYLE
      + "<div class='card'><textarea id='in' aria-label='URL'>https://example.com:8080/docs/page.html?q=abc&lang=ja#section2</textarea><br><br>"
      "<button id='btn'>分解する</button></div><div id='out' class='card'></div>"
      "<p class='note'>この分解は、URLの基本形に沿った簡易的なものです。特殊な形式や、ブラウザが自動で補う処理(小文字化・既定ポートの省略など)までは再現しません。各部分の意味は<a href='structure.html'>URLの仕組み</a>を見てください。</p>"
      + script(PARSE_JS))

    p("query.html", "クエリ文字列読み取りツール|キーと値の一覧",
      "URLの「?」以降(クエリ文字列)を、キーと値の表にして読みやすくします。%表記と+も元の文字に戻します。",
      "<h1>クエリ読み取り</h1><p>URL全体でも、「?」以降だけでも貼り付けられます。「#」以降は無視します。</p>" + STYLE
      + "<div class='card'><textarea id='in' aria-label='URLまたはクエリ文字列'>https://example.com/search?q=%E6%A4%9C%E7%B4%A2+%E8%AA%9E%E5%8F%A5&page=2&lang=ja&flag</textarea><br><br>"
      "<button id='btn'>読み取る</button></div><div id='out' class='card'></div>"
      "<h2>読み取りのルール</h2><ul><li>項目は <code>&amp;</code> で区切り、最初の <code>=</code> の前がキー、後ろが値</li>"
      "<li><code>=</code> がない項目は、値が空として扱う</li><li><code>+</code> は空白に、%表記は元の文字に戻す</li><li>同じキーが複数あれば、そのまま複数行で表示する</li></ul>"
      + script(QUERY_JS))

    p("structure.html", "URLの仕組み|各部分の名前と役割",
      "URLがスキーム・ホスト・パス・クエリ・フラグメントでできていることを、例とともに解説します。",
      "<h1>URLの仕組み</h1><p>URLは、インターネット上のものの場所を示す文字列です。次の例で、各部分を見てみましょう。</p>"
      "<pre>https://user@example.com:8080/docs/page.html?q=abc&amp;lang=ja#section2</pre>"
      "<table><tr><th>部分</th><th>例</th><th>役割</th></tr>"
      "<tr><th>スキーム</th><td><code>https</code></td><td>通信の方式。<code>:</code> で終わる</td></tr>"
      "<tr><th>ユーザー情報</th><td><code>user</code></td><td>省略されることが多い。最近は使わない方がよい</td></tr>"
      "<tr><th>ホスト</th><td><code>example.com</code></td><td>接続先の名前</td></tr>"
      "<tr><th>ポート</th><td><code>8080</code></td><td>接続先の入り口の番号。省略すると、スキームごとの標準が使われる</td></tr>"
      "<tr><th>パス</th><td><code>/docs/page.html</code></td><td>接続先の中での場所。<code>/</code> で区切る</td></tr>"
      "<tr><th>クエリ</th><td><code>q=abc&amp;lang=ja</code></td><td>追加の条件。<code>?</code> のあとに「キー=値」を <code>&amp;</code> でつなぐ</td></tr>"
      "<tr><th>フラグメント</th><td><code>section2</code></td><td>ページ内の位置。<code>#</code> のあと。サーバーには通常送られない</td></tr></table>"
      "<h2>日本語がURLに入るとき</h2><p>URLに使える文字は限られています。日本語などは、<a href='encode.html'>パーセントエンコーディング</a>で、使える文字の並びに直して送ります。ブラウザのアドレス欄では日本語に見えていても、内部では%表記になっていることがあります。</p>"
      "<p>自分のURLを分けてみるには<a href='parse.html'>URL分解</a>を使ってください。</p>"
      "<p class='note'>細かい規則は、公式の仕様書で確認してください。</p>")

    rows = [("空白", "%20"), ("!", "%21"), ("#", "%23"), ("$", "%24"), ("%", "%25"), ("&", "%26"), ("+", "%2B"), (",", "%2C"),
            ("/", "%2F"), (":", "%3A"), (";", "%3B"), ("=", "%3D"), ("?", "%3F"), ("@", "%40"), ("あ", "%E3%81%82")]
    # 一覧の値は基準実装で生成し、手書きの誤りを防ぐ
    trs = ""
    for ch, _ in rows:
        c = " " if ch == "空白" else ch
        trs += (f"<tr><th>{esc(ch)}</th><td><code>{esc(encode_component(c))}</code></td>"
                f"<td>{'変換されない' if encode_uri(c) == c else '変換される'}</td></tr>")
    p("reserved.html", "URLの予約文字と変換の早見表",
      "URLの区切りに使う予約文字と、パーセントエンコーディングの対応を早見表にしました。",
      "<h1>予約文字と変換の早見表</h1><p>URLでは、<code>/</code> <code>?</code> <code>#</code> <code>&amp;</code> <code>=</code> などが、区切りとして特別な意味を持ちます。これらを値の一部として使いたいときは、%表記にします。</p>"
      f"<table><tr><th>文字</th><th>部品用の変換結果</th><th>URL全体用</th></tr>{trs}</table>"
      "<h2>そのまま使える文字</h2><p>英字(大文字・小文字)、数字、そして <code>-</code> <code>_</code> <code>.</code> <code>~</code> は、通常、変換せずに使えます。</p>"
      "<h2>考え方</h2><ul><li>値の中に区切り記号を入れたいなら、その値だけを<a href='encode.html'>部品用</a>で変換してから、URLに組み込む</li>"
      "<li>URL全体をまとめて部品用で変換すると、区切りまで変わってしまい、URLとして使えなくなる</li></ul>"
      "<p class='note'>どの文字を変換すべきかは、使う場所(パス・クエリなど)や実装で細部が異なります。公式の仕様や、使うサービスの案内で確認してください。</p>")

    p("garbled.html", "URLの文字化けと原因",
      "URLのデコード結果が文字化けする原因(文字コードの違い、二重エンコードなど)と、確かめ方を解説します。",
      "<h1>URLの文字化けと原因</h1><p>%表記を元に戻したのに、読めない文字になることがあります。主な原因は次のとおりです。</p>"
      "<table><tr><th>原因</th><th>見分け方</th><th>対処</th></tr>"
      "<tr><th>文字コードの違い</th><td>古いシステムでは、UTF-8ではなく別の文字コードで%表記が作られていることがある</td><td>作った側の文字コードを確認する</td></tr>"
      "<tr><th>二重エンコード</th><td>デコードしても、まだ%が残っている(例: <code>%2520</code>)</td><td>もう一度デコードする。そもそも2回変換しない作りにする</td></tr>"
      "<tr><th>途中で切れている</th><td>末尾が%や、%のあとが1桁になっている</td><td>元のURLを全部コピーし直す</td></tr>"
      "<tr><th>+と空白の混同</th><td>空白があるはずの場所に+が出る、またはその逆</td><td>形式(フォーム用か、URLのパスか)を確認する</td></tr></table>"
      "<h2>確かめる手順</h2><ol><li><a href='decode.html'>デコード</a>して、%が残っていないか見る</li><li>残っていれば、もう一度デコードする</li><li>それでも読めなければ、文字コードや、途中で切れていないかを疑う</li></ol>"
      "<p class='note'>%2520 の「25」は、%記号自体を表す表記です。二重エンコードの代表的な見分け方です。</p>")

    terms = [("URL", "ネット上のものの場所を示す文字列。ウェブのアドレス"),
             ("スキーム", "URLの先頭の、通信方式を示す部分。https など"),
             ("ホスト", "接続先の名前。ドメイン名やIPアドレス"),
             ("ポート", "接続先の入り口を区別する番号"),
             ("パス", "接続先の中での場所を示す部分。/ で区切る"),
             ("クエリ文字列", "URLの ? 以降の、キーと値の並び"),
             ("フラグメント", "URLの # 以降の、ページ内の位置を示す部分"),
             ("パーセントエンコーディング", "文字を、%と16進数2桁の並びで表す方法。URLエンコードとも呼ぶ"),
             ("予約文字", "URLの区切りなどで特別な意味を持つ記号"),
             ("UTF-8", "文字をバイトの並びで表す方法のひとつ。URLの%表記でも広く使われる")]
    trs = "".join(f"<tr><th>{esc(a)}</th><td>{esc(b)}</td></tr>" for a, b in terms)
    p("terms.html", "URL関連の用語集",
      "スキーム、ホスト、パス、クエリ、フラグメント、パーセントエンコーディングなど、URLで使う用語を短く説明します。",
      f"<h1>用語集</h1><table><tr><th>用語</th><th>意味</th></tr>{trs}</table><p><a href='structure.html'>URLの仕組み</a></p>")

    p("faq.html", "URLエンコードのよくある質問",
      "空白が%20になるか+になるか、二重エンコード、日本語のURLなど、URLの変換に関するよくある疑問に答えます。",
      "<h1>よくある質問</h1>"
      "<h2>空白は %20 と + のどちらですか?</h2><p>URLのパスでは <code>%20</code> が一般的です。フォームの送信形式(クエリ)では <code>+</code> が空白を表すことがあります。どちらを使うかは、受け取る側の取り決めで確認してください。</p>"
      "<h2>URL全体をエンコードしてよいですか?</h2><p>区切り記号まで変換されるため、通常は避けます。値の部分だけを<a href='encode.html'>変換</a>して、組み立てるのが基本です。</p>"
      "<h2>大文字と小文字はどちらで書きますか?</h2><p>%のあとの16進数は、大文字でも小文字でも同じ意味として読み取れるのが一般的です。このサイトのツールは、出力を大文字にそろえます。</p>"
      "<h2>日本語のドメイン名はどうなりますか?</h2><p>ドメイン名の部分は、パスなどとは別の仕組みで変換されます。詳しくは、ドメインを扱うサービスの案内などで確認してください。</p>"
      "<h2>入力したURLは送信されますか?</h2><p>いいえ。処理はブラウザの中だけで行われます。</p>"
      "<h2>デコードに失敗します</h2><p><a href='garbled.html'>URLの文字化けと原因</a>を確認してください。</p>")
