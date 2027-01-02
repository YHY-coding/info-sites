"""Base64変換と、エンコードとの違いの解説。
規約: META と build(page, write) を持つ。出力は docs/base64-tools/ 配下。"""
import base64
import html
import re

META = dict(slug="base64-tools", name="Base64変換ツールと仕組みの解説",
            desc="ブラウザの中だけで文字列とBase64を相互変換できる無料ツールと、Base64の仕組み・URL用の形式・暗号化やハッシュとの違いの解説")
SITE = dict(name=META["name"], home="index.html")
NAV = [("エンコード", "encode.html"), ("デコード", "decode.html"), ("URL用形式", "urlsafe.html"), ("仕組み", "how.html"),
       ("変換表", "table.html"), ("暗号との違い", "not-encryption.html"), ("使われ方", "uses.html"), ("用語", "terms.html"), ("FAQ", "faq.html")]
DISC = ("本サイトの結果は概算・目安です。Base64の細部(改行の入れ方、パディングの扱いなど)は、使うシステムや規格で異なることがあります。"
        "実際の仕様は、公式の規格書や各サービスの案内で確認してください。"
        "変換はブラウザの中だけで行われ、入力した内容は送信されません。")

ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"


def esc(s):
    return html.escape(s, quote=True)


# ---- Python側の基準実装(ブラウザ側JSと一致することを node で確認する) ----
def encode_text(s, urlsafe=False, pad=True):
    """文字列をUTF-8にして、Base64文字列にする。"""
    b = s.encode("utf-8")
    r = base64.urlsafe_b64encode(b) if urlsafe else base64.b64encode(b)
    r = r.decode("ascii")
    return r if pad else r.rstrip("=")


def decode_to_bytes(s):
    """空白・改行を無視し、標準形式とURL用形式の両方を受け付け、パディングは省略可。不正なら ValueError。"""
    t = re.sub(r"\s+", "", s)
    t = t.replace("-", "+").replace("_", "/")
    t = t.rstrip("=")
    if not re.fullmatch(r"[A-Za-z0-9+/]*", t) or len(t) % 4 == 1:
        raise ValueError("bad base64")
    t += "=" * (-len(t) % 4)
    return base64.b64decode(t)


def decode_text(s):
    """UTF-8として読めれば文字列、読めなければ None(バイナリ)。"""
    b = decode_to_bytes(s)
    try:
        return b.decode("utf-8")
    except UnicodeDecodeError:
        return None


def hex_of(b):
    return " ".join(f"{x:02x}" for x in b)


# ---- ブラウザ側JS(btoa/atob には頼らず、自前で実装) ----
CORE_JS = r"""
var ALPHA="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
function toBytes(s){return Array.from(new TextEncoder().encode(s))}
function b64FromBytes(b){var o='';for(var i=0;i<b.length;i+=3){var a=b[i],c=b[i+1],d=b[i+2];var n=(a<<16)|((c||0)<<8)|(d||0);
o+=ALPHA[(n>>18)&63]+ALPHA[(n>>12)&63]+(c===undefined?'=':ALPHA[(n>>6)&63])+(d===undefined?'=':ALPHA[n&63])}return o}
function encodeText(s,urlsafe,pad){var r=b64FromBytes(toBytes(s));if(urlsafe)r=r.replace(/\+/g,'-').replace(/\//g,'_');if(!pad)r=r.replace(/=+$/,'');return r}
function decodeToBytes(s){var t=s.replace(/\s+/g,'').replace(/-/g,'+').replace(/_/g,'/').replace(/=+$/,'');
if(!/^[A-Za-z0-9+\/]*$/.test(t)||t.length%4===1)throw new Error('bad base64');
var out=[];var buf=0,bits=0;for(var i=0;i<t.length;i++){buf=(buf<<6)|ALPHA.indexOf(t[i]);bits+=6;if(bits>=8){bits-=8;out.push((buf>>bits)&255);buf&=(1<<bits)-1}}return out}
function decodeText(s){var b=decodeToBytes(s);try{return new TextDecoder('utf-8',{fatal:true}).decode(new Uint8Array(b))}catch(e){return null}}
function hexOf(b){return b.map(function(x){return ('0'+x.toString(16)).slice(-2)}).join(' ')}
function $(id){return document.getElementById(id)}
function escHtml(t){return String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')}
if(typeof module!=='undefined')module.exports={encodeText:encodeText,decodeToBytes:decodeToBytes,decodeText:decodeText,hexOf:hexOf};
"""

ENC_JS = """
if(typeof document!=='undefined'){
function run(){var t=$('in').value;if(t===''){$('out').textContent='文字を入力してください';return}
var r=encodeText(t,$('url').checked,$('pad').checked);
$('out').innerHTML='<pre>'+escHtml(r)+'</pre><p class="note">入力 '+toBytes(t).length+' バイト → 出力 '+r.length+' 文字</p>'}
$('btn').onclick=run;}
"""

DEC_JS = """
if(typeof document!=='undefined'){
function run(){var t=$('in').value;if(t.trim()===''){$('out').textContent='Base64の文字列を入力してください';return}
try{var b=decodeToBytes(t);var s=decodeText(t);
if(s!==null){$('out').innerHTML='<pre>'+escHtml(s)+'</pre><p class="note">'+b.length+' バイト。UTF-8の文字として読み取りました。</p>'}
else{$('out').innerHTML='<p>UTF-8の文字としては読めませんでした(画像などのバイナリの可能性があります)。16進数で表示します。</p><pre>'+hexOf(b.slice(0,256))+(b.length>256?' ...':'')+'</pre><p class="note">'+b.length+' バイト</p>'}}
catch(e){$('out').innerHTML='<p class="note">デコードできませんでした。使える文字は英数字と + / (URL用は - _)と、末尾の = だけです。途中で切れていないかも確認してください。</p>'}}
$('btn').onclick=run;}
"""


def script(extra):
    return f"<script>{CORE_JS}{extra}</script>"


STYLE = "<style>textarea{width:100%;min-height:7rem;font-family:ui-monospace,Menlo,Consolas,monospace}pre{white-space:pre-wrap;word-break:break-all;overflow:auto}</style>"


def build(page, write):
    slug = META["slug"]
    p = lambda path, title, desc, body: page(SITE, f"{slug}/{path}", title, desc, body, NAV, DISC)

    p("index.html", "Base64変換ツールと仕組みの解説",
      "文字列とBase64の相互変換を、ブラウザの中だけで行えます。Base64の仕組みや、暗号化との違いも解説します。",
      "<h1>Base64変換ツールと仕組みの解説</h1><p>Base64は、バイトの並びを、英数字と記号だけの文字列で表す方法です。変換はブラウザの中だけで行われ、入力は外部に送信されません。</p>"
      "<div class='card'><a href='encode.html'><strong>Base64エンコード</strong></a><br>文字列を、Base64の文字列に変換する</div>"
      "<div class='card'><a href='decode.html'><strong>Base64デコード</strong></a><br>Base64の文字列を、元の文字列に戻す</div>"
      "<h2>解説</h2><ul class='links'><li><a href='urlsafe.html'>URL用の形式(Base64URL)</a></li><li><a href='how.html'>Base64の仕組み</a></li>"
      "<li><a href='table.html'>変換表</a></li><li><a href='not-encryption.html'>エンコード・暗号化・ハッシュの違い</a></li>"
      "<li><a href='uses.html'>Base64の使われ方</a></li><li><a href='terms.html'>用語集</a></li><li><a href='faq.html'>よくある質問</a></li></ul>")

    p("encode.html", "Base64エンコードツール|ブラウザ内で処理",
      "文字列をUTF-8のバイトにしてから、Base64の文字列に変換します。URL用の形式やパディングの有無も選べます。",
      "<h1>Base64エンコード</h1><p>変換したい文字を入力してください。日本語などは、UTF-8のバイトにしてから変換します。</p>" + STYLE
      + "<div class='card'><textarea id='in' aria-label='変換する文字'>Hello, 世界!</textarea><br>"
      "<label><input id='url' type='checkbox'> URL用の形式にする(+ を - に、/ を _ に置き換える)</label><br>"
      "<label><input id='pad' type='checkbox' checked> 末尾の = を付ける</label><br><br>"
      "<button id='btn'>変換する</button></div><div id='out' class='card'></div>"
      "<p class='note'>Base64は暗号化ではありません。誰でも元に戻せるので、秘密にしたい内容には使えません(<a href='not-encryption.html'>違いの解説</a>)。</p>"
      + script(ENC_JS))

    p("decode.html", "Base64デコードツール|ブラウザ内で処理",
      "Base64の文字列を、元の文字列に戻します。URL用の形式にも対応し、文字として読めない場合は16進数で表示します。",
      "<h1>Base64デコード</h1><p>Base64の文字列を貼り付けてください。空白や改行は無視します。標準の形式とURL用の形式のどちらも読み取れます。</p>" + STYLE
      + "<div class='card'><textarea id='in' aria-label='デコードする文字列'>SGVsbG8sIOS4lueVjCE=</textarea><br><br>"
      "<button id='btn'>戻す</button></div><div id='out' class='card'></div>"
      "<p class='note'>結果がUTF-8の文字として読めない場合は、画像や圧縮データなどのバイナリの可能性があります。その場合は先頭の一部を16進数で表示します。</p>"
      + script(DEC_JS))

    p("urlsafe.html", "Base64URL(URL用の形式)とは",
      "標準のBase64とURL用の形式の違い(+ と / の置き換え、パディングの省略)と、使い分けを解説します。",
      "<h1>URL用の形式(Base64URL)</h1><p>標準のBase64には、<code>+</code> と <code>/</code> と <code>=</code> が含まれます。これらはURLやファイル名の中で特別な意味を持つため、そのままでは扱いにくいことがあります。そこで、次のように置き換えた「URL用の形式」があります。</p>"
      "<table><tr><th>項目</th><th>標準</th><th>URL用</th></tr>"
      "<tr><th>62番目の文字</th><td><code>+</code></td><td><code>-</code></td></tr>"
      "<tr><th>63番目の文字</th><td><code>/</code></td><td><code>_</code></td></tr>"
      "<tr><th>末尾の <code>=</code></th><td>付ける</td><td>省略することが多い</td></tr></table>"
      "<h2>使い分け</h2><ul><li>URLの一部やファイル名に入れるなら、URL用の形式</li><li>メール本文など、標準の形式を求められる場所では、標準</li></ul>"
      "<p>このサイトの<a href='encode.html'>エンコード</a>は、チェックひとつで切り替えられます。<a href='decode.html'>デコード</a>は、どちらの形式も自動で読み取ります。</p>"
      "<p class='note'>どちらの形式を使うかは、やりとりする相手のシステムの取り決めで決まります。公式の仕様や案内で確認してください。</p>")

    p("how.html", "Base64の仕組み|3バイトを4文字に",
      "Base64が、3バイトを4つの6ビットに分けて文字に対応させる仕組みと、データが約3分の1増える理由を解説します。",
      "<h1>Base64の仕組み</h1><p>コンピューターのデータは、8ビットのかたまり(バイト)の並びです。Base64は、この並びを、64種類の文字だけで表し直す方法です。</p>"
      "<h2>変換の手順</h2><ol><li>データを3バイト(24ビット)ずつに区切る</li><li>24ビットを、6ビットずつ4つに分ける(6ビットは0〜63の数)</li>"
      "<li>それぞれの数を、<a href='table.html'>変換表</a>の文字に置き換える</li><li>最後の区切りが3バイトに満たないときは、足りない分を <code>=</code> で埋める(パディング)</li></ol>"
      "<h2>例: 「Man」</h2><table><tr><th>文字</th><td>M</td><td>a</td><td>n</td></tr><tr><th>バイト(2進数)</th><td>01001101</td><td>01100001</td><td>01101110</td></tr></table>"
      "<p>つなげると <code>010011010110000101101110</code>。6ビットずつに分けると <code>010011</code> <code>010110</code> <code>000101</code> <code>101110</code>、つまり 19, 22, 5, 46。変換表で対応させると <code>TWFu</code> になります。</p>"
      "<h2>サイズの増え方</h2><p>3バイトが4文字になるので、データ量はおよそ4/3倍(約33%増)になります。パディングや、改行を入れる形式では、さらに少し増えます。</p>"
      "<h2>パディングの数</h2><ul><li>元のバイト数が3の倍数 → <code>=</code> なし</li><li>あまりが1バイト → <code>==</code></li><li>あまりが2バイト → <code>=</code></li></ul>"
      "<p class='note'>規格によっては、76文字ごとに改行を入れるなどの決まりがあります。詳細は公式の規格で確認してください。</p>")

    trs = ""
    for i in range(0, 64, 16):
        trs += "<tr>" + "".join(f"<td>{j}</td><td><code>{esc(ALPHA[j])}</code></td>" for j in range(i, i + 16)) + "</tr>"
    half = ""
    for r in range(16):
        half += "<tr>" + "".join(f"<td>{j}</td><td><code>{esc(ALPHA[j])}</code></td>" for j in (r, r + 16, r + 32, r + 48)) + "</tr>"
    p("table.html", "Base64の変換表(0〜63の文字)",
      "Base64で使う64文字(A-Z、a-z、0-9、+、/)と、0〜63の番号の対応表です。",
      "<h1>Base64の変換表</h1><p>6ビットで表せる0〜63の数に、次の文字が対応します。</p>"
      f"<table><tr><th>番号</th><th>文字</th><th>番号</th><th>文字</th><th>番号</th><th>文字</th><th>番号</th><th>文字</th></tr>{half}</table>"
      "<h2>覚え方</h2><ul><li>0〜25: 大文字の A〜Z</li><li>26〜51: 小文字の a〜z</li><li>52〜61: 数字の 0〜9</li><li>62: <code>+</code>(URL用は <code>-</code>)</li><li>63: <code>/</code>(URL用は <code>_</code>)</li></ul>"
      "<p>パディング用の <code>=</code> は、この64文字には含まれません。仕組みは<a href='how.html'>Base64の仕組み</a>を見てください。</p>")

    p("not-encryption.html", "エンコード・暗号化・ハッシュの違い",
      "Base64のようなエンコード、暗号化、ハッシュの違いを、目的と元に戻せるかどうかで整理して解説します。",
      "<h1>エンコード・暗号化・ハッシュの違い</h1><p>Base64は「エンコード(符号化)」の一種です。見た目が読めない文字列になるため、暗号化と混同されがちですが、目的がまったく違います。</p>"
      "<table><tr><th>種類</th><th>目的</th><th>元に戻せるか</th><th>鍵</th></tr>"
      "<tr><th>エンコード(Base64など)</th><td>データを別の表現に直す。使える文字の制限に合わせる</td><td>誰でも戻せる</td><td>不要</td></tr>"
      "<tr><th>暗号化</th><td>鍵を持つ人以外に、内容を読ませない</td><td>鍵があれば戻せる</td><td>必要</td></tr>"
      "<tr><th>ハッシュ</th><td>データの「指紋」を作る。改ざんや一致の確認に使う</td><td>戻せない(一方向)</td><td>通常は不要</td></tr></table>"
      "<h2>大事な注意</h2><ul><li>Base64にした文字列は、<a href='decode.html'>デコード</a>するだけで誰でも読める。パスワードなどの秘密を守る手段にはならない</li>"
      "<li>設定ファイルなどでBase64の値を見かけても、「隠されている」とは考えない</li></ul>"
      "<p class='note'>安全な保管や通信の方法は、公式のガイドラインや専門家の案内で確認してください。</p>")

    p("uses.html", "Base64の使われ方",
      "メールの添付、データURI、認証情報の受け渡し、トークンなど、Base64が使われる代表的な場面を紹介します。",
      "<h1>Base64の使われ方</h1><p>Base64は、「文字しか扱えない場所で、バイナリのデータを運びたい」ときに使われます。</p>"
      "<table><tr><th>場面</th><th>使われ方</th></tr>"
      "<tr><th>メールの添付</th><td>画像や文書などのバイナリを、文字だけのメールの仕組みで送るために使われる</td></tr>"
      "<tr><th>データURI</th><td>小さな画像などを、<code>data:</code> で始まる文字列としてHTMLやCSSに直接書く</td></tr>"
      "<tr><th>認証情報の受け渡し</th><td>一部の認証方式で、ユーザー名などを組み合わせた文字列をBase64にして送る。秘密を守る仕組みではないので、通信の保護が別に必要</td></tr>"
      "<tr><th>トークン</th><td>URL用の形式が、署名つきのトークンなどの部品に使われることがある</td></tr>"
      "<tr><th>設定・データの埋め込み</th><td>JSONなど、文字しか書けない形式の中に、バイナリを入れる</td></tr></table>"
      "<h2>向かない使い方</h2><ul><li>秘密の保護(<a href='not-encryption.html'>暗号化ではない</a>)</li><li>サイズの節約(約33%増える。<a href='how.html'>仕組み</a>)</li></ul>"
      "<p class='note'>各場面での正確な形式は、それぞれの公式の規格や案内で確認してください。</p>")

    terms = [("Base64", "バイトの並びを、64種類の文字で表す方法"),
             ("エンコード(符号化)", "データを、別の表現に直すこと。元に戻せる"),
             ("デコード(復号)", "エンコードされたデータを、元に戻すこと"),
             ("パディング", "長さをそろえるために、末尾に = を足すこと"),
             ("Base64URL", "+ と / を - と _ に置き換えた、URLで扱いやすい形式"),
             ("バイト", "8ビットのかたまり。データの基本的な単位"),
             ("UTF-8", "文字をバイトの並びで表す方法のひとつ"),
             ("暗号化", "鍵を使って、内容を読めなくすること"),
             ("ハッシュ", "データから、決まった長さの値を作る一方向の計算"),
             ("データURI", "データそのものを、URLの形で書く方法")]
    trs = "".join(f"<tr><th>{esc(a)}</th><td>{esc(b)}</td></tr>" for a, b in terms)
    p("terms.html", "Base64関連の用語集",
      "Base64、エンコード、パディング、Base64URL、ハッシュなど、関連する用語を短く説明します。",
      f"<h1>用語集</h1><table><tr><th>用語</th><th>意味</th></tr>{trs}</table><p><a href='how.html'>Base64の仕組み</a></p>")

    p("faq.html", "Base64のよくある質問",
      "Base64は暗号化か、なぜ末尾に=が付くか、日本語はどう扱うかなど、よくある疑問に答えます。",
      "<h1>よくある質問</h1>"
      "<h2>Base64は暗号化ですか?</h2><p>いいえ。誰でも元に戻せる変換で、秘密を守る力はありません。<a href='not-encryption.html'>違いの解説</a>を見てください。</p>"
      "<h2>なぜ末尾に = が付くのですか?</h2><p>元のバイト数が3の倍数でないとき、長さをそろえるための詰め物です。<a href='how.html'>仕組み</a>を見てください。</p>"
      "<h2>日本語はどうなりますか?</h2><p>このサイトのツールは、文字をUTF-8のバイトにしてから変換します。相手のシステムが別の文字コードを使っている場合、結果が一致しないことがあります。</p>"
      "<h2>デコードすると文字化けします</h2><p>元のデータが文字ではなくバイナリ(画像など)か、UTF-8以外の文字コードの可能性があります。文字として読めないときは、このサイトは16進数で表示します。</p>"
      "<h2>入力した内容は送信されますか?</h2><p>いいえ。処理はブラウザの中だけで行われます。</p>"
      "<h2>+ と - のどちらを使いますか?</h2><p>相手の取り決め次第です。<a href='urlsafe.html'>URL用の形式</a>を見てください。</p>")
