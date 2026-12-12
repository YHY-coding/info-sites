"""パスワード生成ツール(ブラウザ内のみ)と、安全なパスワードの考え方。
規約: META と build(page, write) を持つ。出力は docs/password-gen/ 配下。"""
import html
import math

META = dict(slug="password-gen", name="パスワード生成ツールと安全なパスワードの考え方",
            desc="ブラウザの中だけでパスワードを生成し、長さと文字種から強さ(ビット数)を計算できる無料ツールと、安全なパスワードの考え方の解説")
SITE = dict(name=META["name"], home="index.html")
NAV = [("生成", "generate.html"), ("強さの計算", "entropy.html"), ("長さと文字種の早見表", "table.html"), ("基本の考え方", "basics.html"),
       ("やりがちな間違い", "mistakes.html"), ("管理の方法", "manager.html"), ("二段階認証", "mfa.html"), ("用語", "terms.html"), ("FAQ", "faq.html")]
DISC = ("本サイトの結果は概算・目安です。強さの数値は、文字がまったくランダムに選ばれたと仮定した理論上の値で、実際の安全性を保証するものではありません。"
        "サービスごとのパスワードの規則(長さ・使える記号など)は、各サービスの公式の案内で確認してください。"
        "パスワードの生成も強さの計算も、ブラウザの中だけで行われ、入力や結果は送信されません。")

LOWER = "abcdefghijklmnopqrstuvwxyz"
UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
DIGIT = "0123456789"
SYMBOL = "!#$%&*+-=?@^_"
AMBIG = "O0oIl1"


def esc(s):
    return html.escape(s, quote=True)


# ---- Python側の基準実装(ブラウザ側JSと一致することを node で確認する) ----
def build_pool(lower, upper, digit, symbol, no_ambig):
    s = (LOWER if lower else "") + (UPPER if upper else "") + (DIGIT if digit else "") + (SYMBOL if symbol else "")
    if no_ambig:
        s = "".join(c for c in s if c not in AMBIG)
    return s


def gen_password(length, pool, byte_source):
    """byte_source: 0〜255 の整数のイテレータ。偏りを避けるため、範囲外の値は捨てる(棄却法)。"""
    n = len(pool)
    limit = 256 - 256 % n
    out = []
    it = iter(byte_source)
    while len(out) < length:
        b = next(it)
        if b < limit:
            out.append(pool[b % n])
    return "".join(out)


def entropy_bits(length, pool_size):
    return length * math.log2(pool_size)


def avg_guess_seconds(bits, rate):
    """平均で、全体の半分を試した時点で当たると仮定した秒数。"""
    return 2 ** (bits - 1) / rate


def human_time(sec):
    units = [("年", 365 * 86400), ("日", 86400), ("時間", 3600), ("分", 60), ("秒", 1)]
    if sec < 1:
        return "1秒未満"
    if sec >= 1e15 * 365 * 86400:
        return "桁が大きすぎるため省略(事実上、尽きない水準)"
    for name, v in units:
        if sec >= v:
            x = sec / v
            if x >= 1e9:
                m, e = f"{x:.2e}".split("e")
                return f"約{m}e{int(e):+d}{name}"
            return f"{round(x):,}{name}"
    return "1秒未満"


# ---- ブラウザ側JS ----
CORE_JS = """
var LOWER='abcdefghijklmnopqrstuvwxyz',UPPER='ABCDEFGHIJKLMNOPQRSTUVWXYZ',DIGIT='0123456789',SYMBOL='!#$%&*+-=?@^_',AMBIG='O0oIl1';
function buildPool(lo,up,di,sy,na){var s=(lo?LOWER:'')+(up?UPPER:'')+(di?DIGIT:'')+(sy?SYMBOL:'');if(na){var t='';for(var i=0;i<s.length;i++){if(AMBIG.indexOf(s[i])<0)t+=s[i]}s=t}return s}
function genPassword(length,pool,nextByte){var n=pool.length,limit=256-256%n,out='';while(out.length<length){var b=nextByte();if(b<limit)out+=pool[b%n]}return out}
function entropyBits(length,n){return length*Math.log(n)/Math.LN2}
function avgGuessSeconds(bits,rate){return Math.pow(2,bits-1)/rate}
function humanTime(sec){var u=[['年',365*86400],['日',86400],['時間',3600],['分',60],['秒',1]];if(sec<1)return '1秒未満';if(sec>=1e15*365*86400)return '桁が大きすぎるため省略(事実上、尽きない水準)';for(var i=0;i<u.length;i++){if(sec>=u[i][1]){var x=sec/u[i][1];if(x>=1e9)return '約'+x.toExponential(2)+u[i][0];return Math.round(x).toLocaleString('ja-JP')+u[i][0]}}return '1秒未満'}
function $(id){return document.getElementById(id)}
function strengthLabel(b){return b<40?'弱い':b<60?'やや弱い':b<80?'ふつう':b<100?'強い':'とても強い'}
if(typeof module!=='undefined')module.exports={buildPool:buildPool,genPassword:genPassword,entropyBits:entropyBits,avgGuessSeconds:avgGuessSeconds,humanTime:humanTime};
"""

GEN_JS = """
if(typeof document!=='undefined'){
function randByteSource(){var buf=new Uint8Array(256),pos=256;return function(){if(pos>=256){crypto.getRandomValues(buf);pos=0}return buf[pos++]}}
function run(){var len=parseInt($('len').value,10);
var pool=buildPool($('lo').checked,$('up').checked,$('di').checked,$('sy').checked,$('na').checked);
if(!(len>=1&&len<=128)){$('out').textContent='長さは1〜128で入力してください';return}
if(pool.length<2){$('out').textContent='文字の種類を1つ以上選んでください';return}
if(!window.crypto||!crypto.getRandomValues){$('out').textContent='このブラウザは安全な乱数に対応していません';return}
var next=randByteSource(),n=parseInt($('cnt').value,10)||1,h='';
for(var i=0;i<n;i++){h+='<div class="pw">'+genPassword(len,pool,next).replace(/&/g,'&amp;').replace(/</g,'&lt;')+'</div>'}
var b=entropyBits(len,pool.length);
$('out').innerHTML=h+'<p class="note">文字の候補: '+pool.length+'種類 / 理論上の強さ: 約'+Math.round(b)+'ビット('+strengthLabel(b)+')</p>'}
$('btn').onclick=run;run()}
"""

ENT_JS = """
if(typeof document!=='undefined'){
function run(){var len=parseFloat($('len').value),n=parseFloat($('n').value),rate=parseFloat($('rate').value);
if(!(len>=1)||!(n>=2)||!(rate>0)){$('out').textContent='長さは1以上、文字の種類は2以上、試行回数は0より大きい数を入力してください';return}
var b=entropyBits(len,n),t=avgGuessSeconds(b,rate);
$('out').innerHTML='<table><tr><th>理論上の強さ</th><td><span class="big">'+(Math.round(b*10)/10)+' ビット</span></td></tr><tr><th>組み合わせの数</th><td>約 2<sup>'+Math.round(b)+'</sup></td></tr><tr><th>平均して当たるまでの時間(仮定)</th><td>'+humanTime(t)+'</td></tr></table>'}
$('btn').onclick=run;run()}
"""


def script(extra):
    return f"<script>{CORE_JS}{extra}</script>"


def build(page, write):
    slug = META["slug"]
    p = lambda path, title, desc, body: page(SITE, f"{slug}/{path}", title, desc, body, NAV, DISC)

    p("index.html", "パスワード生成ツールと安全なパスワードの考え方",
      "ブラウザの中だけでパスワードを生成し、長さと文字種から理論上の強さを計算できます。安全なパスワードの考え方も解説します。",
      "<h1>パスワード生成ツールと安全なパスワードの考え方</h1><p>ランダムなパスワードの生成、強さの計算、そして「そもそもどう守るか」の解説をまとめたサイトです。生成も計算もブラウザの中だけで行われ、外部には送信されません。</p>"
      "<div class='card'><a href='generate.html'><strong>パスワード生成</strong></a><br>長さと文字の種類を選んで、ランダムなパスワードを作る</div>"
      "<div class='card'><a href='entropy.html'><strong>強さの計算</strong></a><br>長さと文字の種類から、理論上の強さ(ビット数)を求める</div>"
      "<div class='card'><a href='table.html'><strong>長さと文字種の早見表</strong></a><br>長さを変えると強さがどう変わるかを一覧で見る</div>"
      "<h2>解説</h2><ul class='links'><li><a href='basics.html'>安全なパスワードの基本の考え方</a></li><li><a href='mistakes.html'>やりがちな間違い</a></li>"
      "<li><a href='manager.html'>パスワードの管理の方法</a></li><li><a href='mfa.html'>二段階認証の考え方</a></li>"
      "<li><a href='terms.html'>用語集</a></li><li><a href='faq.html'>よくある質問</a></li></ul>")

    p("generate.html", "パスワード生成ツール|ブラウザ内で作成",
      "長さと文字の種類を選んで、ランダムなパスワードを生成します。ブラウザの安全な乱数を使い、結果は送信されません。",
      "<h1>パスワード生成</h1><p>条件を選んで「生成する」を押してください。生成した文字列は、この画面の中だけに表示されます。</p>"
      "<style>.pw{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:1.1rem;word-break:break-all;padding:6px 0}</style>"
      "<div class='card'><label>長さ(1〜128) <input id='len' type='number' value='16' min='1' max='128'></label><br>"
      "<label>個数 <input id='cnt' type='number' value='3' min='1' max='10'></label><br>"
      "<label><input id='lo' type='checkbox' checked> 英小文字</label> "
      "<label><input id='up' type='checkbox' checked> 英大文字</label> "
      "<label><input id='di' type='checkbox' checked> 数字</label> "
      "<label><input id='sy' type='checkbox'> 記号(" + esc(SYMBOL) + ")</label><br>"
      "<label><input id='na' type='checkbox'> 紛らわしい文字(" + esc(AMBIG) + ")を除く</label><br><br>"
      "<button id='btn'>生成する</button></div><div id='out' class='card'></div>"
      "<p class='note'>サービスによっては使える記号や長さに制限があります。登録先の案内で確認してください。生成したパスワードは、画面を閉じる前に、パスワード管理の方法に沿って保管してください(<a href='manager.html'>管理の方法</a>)。</p>"
      + script(GEN_JS))

    p("entropy.html", "パスワードの強さの計算|ビット数と推定時間",
      "パスワードの長さと文字の種類の数から、理論上の強さ(ビット数)と、仮定した試行回数での平均時間を計算します。",
      "<h1>パスワードの強さの計算</h1><p>文字がまったくランダムに選ばれたと仮定して、長さと文字の種類の数から強さを求めます。人が考えた単語や規則的な文字列には当てはまりません(<a href='basics.html'>基本の考え方</a>)。</p>"
      "<div class='card'><label>長さ(文字数) <input id='len' type='number' value='12' min='1' step='1'></label><br>"
      "<label>文字の種類の数 <input id='n' type='number' value='62' min='2' step='1'></label><br>"
      "<label>1秒あたりの試行回数(仮定) <input id='rate' type='number' value='1000000000' min='1' step='any'></label><br><br>"
      "<button id='btn'>計算する</button></div><div id='out' class='card'></div>"
      "<p class='note'>文字の種類の数の目安: 英小文字のみ26、英小文字+数字36、英大小文字+数字62。試行回数は説明用の仮定で、実際の攻撃の条件は状況により大きく異なります。</p>" + script(ENT_JS))

    # 早見表(ビルド時にPythonで計算した値を表にする)
    sets = [("数字のみ", 10), ("英小文字のみ", 26), ("英大小文字", 52), ("英大小文字+数字", 62), ("英大小文字+数字+記号13種", 75)]
    lens = [8, 10, 12, 16, 20]
    head = "<tr><th>文字の種類</th>" + "".join(f"<th>{l}文字</th>" for l in lens) + "</tr>"
    rows = "".join("<tr><th>" + esc(name) + "(" + str(n) + ")</th>" + "".join(f"<td>{entropy_bits(l, n):.1f}</td>" for l in lens) + "</tr>" for name, n in sets)
    p("table.html", "パスワードの長さと文字種の早見表|強さ(ビット数)",
      "文字の種類と長さごとの、理論上の強さ(ビット数)の一覧と、読み方を解説します。",
      "<h1>長さと文字種の早見表</h1><p>文字がランダムに選ばれた場合の、理論上の強さ(ビット数)です。数値が大きいほど、組み合わせの数が多くなります。</p>"
      f"<table>{head}{rows}</table>"
      "<h2>読み方</h2><ul><li>ビット数が1増えるごとに、組み合わせの数は2倍になります。</li>"
      "<li>文字の種類を増やすより、長さを伸ばすほうが、効果が大きいことが多いです。たとえば英小文字のみ16文字は、英大小文字+数字の10文字より大きな値になります(表で確認できます)。</li>"
      "<li>これは文字をランダムに選んだ場合の値です。意味のある単語や誕生日などを使うと、実際の強さはこれより大きく下がります。</li></ul>"
      "<p><a href='entropy.html'>強さの計算</a>で、好きな条件を試せます。</p>")

    p("basics.html", "安全なパスワードの基本の考え方",
      "長さ、ランダム性、使い回しをしないことなど、安全なパスワードを考えるときの基本を整理しました。",
      "<h1>安全なパスワードの基本の考え方</h1>"
      "<h2>1. 長いほうがよい</h2><p>文字数が増えるほど、組み合わせの数は大きく増えます。短い文字列に記号を混ぜるより、長くするほうが効果的な場合が多いです。サービスが許す範囲で、長めに設定しましょう。</p>"
      "<h2>2. ランダムであること</h2><p>人が思いつく文字列には、偏りがあります。名前、誕生日、キーボードの並び、単語の一部を数字に置き換えた形などは、推測されやすい典型です。パスワード生成ツールなどで機械的に作るのが確実です。</p>"
      "<h2>3. 使い回さない</h2><p>同じパスワードを複数のサービスで使うと、1か所で漏れたときに、ほかの全部が危なくなります。サービスごとに別のものを使うことが、とても大切です。</p>"
      "<h2>4. 覚えるより、管理する</h2><p>サービスの数が多い現在、すべてを暗記するのは現実的ではありません。覚える必要があるのは、少数の大事なものだけにして、残りは安全な方法で管理しましょう(<a href='manager.html'>管理の方法</a>)。</p>"
      "<h2>5. パスワードだけに頼らない</h2><p>二段階認証が使えるサービスでは、有効にしておくと、パスワードが漏れても被害を減らせます(<a href='mfa.html'>二段階認証の考え方</a>)。</p>"
      "<p class='note'>推奨される具体的な長さや運用ルールは、国や機関の公式な案内が更新されることがあります。最新の内容は公式で確認してください。</p>")

    p("mistakes.html", "パスワードでやりがちな間違い",
      "使い回し、単純な置き換え、定期的な小変更、他人への共有など、パスワードでやりがちな間違いと対策をまとめました。",
      "<h1>やりがちな間違い</h1>"
      "<h2>同じパスワードを使い回す</h2><p>最もよくある間違いです。重要なサービスほど、他と共通にしないでください。</p>"
      "<h2>「a」を「@」にするなど、単純な置き換えで安全になると考える</h2><p>こうした定番の置き換えは、推測の際にも想定されやすく、効果は限られます。</p>"
      "<h2>名前・誕生日・好きなものを使う</h2><p>身近な情報は、周囲の人や公開情報から推測されることがあります。</p>"
      "<h2>末尾の数字だけを変えて使い回す</h2><p>「基本の文字列+1」「+2」といった変え方は、1つ知られると、ほかも推測されやすくなります。</p>"
      "<h2>メモを人目につく場所に置く</h2><p>付箋や机の上のメモは、他人に見られる危険があります。保管方法は<a href='manager.html'>管理の方法</a>で整理しています。</p>"
      "<h2>メールやメッセージで、パスワードを他人に送る</h2><p>やり取りの記録が残り、第三者に見られる可能性があります。共有が必要な場合は、サービスの正式な共有機能の利用を検討してください。</p>"
      "<h2>偽のログイン画面に入力してしまう</h2><p>メール内のリンクからログインせず、ブックマークや公式アプリから開く習慣をつけましょう。</p>")

    p("manager.html", "パスワードの管理の方法",
      "パスワード管理ツール、紙での保管、ブラウザの保存機能など、パスワードの管理方法の考え方と注意点を整理しました。",
      "<h1>パスワードの管理の方法</h1><p>安全なパスワードは長くてランダムなので、人が暗記するのには向きません。どう保管するかが重要です。</p>"
      "<h2>パスワード管理ツールを使う</h2><p>多くのパスワードを安全に保管し、必要なときに入力を補助してくれるツールがあります。管理ツールを使う場合は、そのツールを開くための<strong>主となるパスワード</strong>を、長く、他と共通でないものにして、二段階認証も併用することが大切です。どのツールを選ぶかは、提供元の公式情報を確認して、自分で判断してください。</p>"
      "<h2>ブラウザやOSの保存機能</h2><p>手軽で便利ですが、端末自体のロックが弱いと、他人に見られる危険があります。端末にも、画面ロックを設定しましょう。</p>"
      "<h2>紙に書いて保管する</h2><p>インターネット経由で漏れないという利点がありますが、紛失や盗み見のリスクがあります。保管場所と、見られ方に注意してください。</p>"
      "<h2>覚えるべきもの</h2><p>管理ツールの主となるパスワードや、端末のロック解除など、少数に絞って覚えます。</p>"
      "<h2>定期的な見直し</h2><p>使わなくなったサービスの登録は整理し、漏えいの知らせを受けたサービスのパスワードは、すぐ変更しましょう。</p>"
      "<p class='note'>本サイトは特定の製品を推奨しません。各製品の機能や安全性は、提供元の公式情報で確認してください。</p>")

    p("mfa.html", "二段階認証の考え方",
      "パスワードに加えて、もう一段の確認を行う二段階認証の考え方と、種類ごとの特徴を一般論として整理しました。",
      "<h1>二段階認証の考え方</h1><p>二段階認証(多要素認証)は、パスワードに加えて、別の確認方法を組み合わせる仕組みです。パスワードが漏れても、すぐには不正にログインされにくくなります。</p>"
      "<h2>確認の3つの種類</h2><table><tr><th>種類</th><th>例</th></tr><tr><td>知っているもの</td><td>パスワード、暗証番号</td></tr><tr><td>持っているもの</td><td>スマートフォン、セキュリティキー</td></tr><tr><td>自分自身の特徴</td><td>指紋、顔</td></tr></table>"
      "<p>異なる種類を組み合わせるのが基本の考え方です。</p>"
      "<h2>よくある方法</h2><ul><li><strong>認証アプリ</strong>: 一定時間ごとに変わる数字を表示するアプリ</li><li><strong>SMSなどで届く確認コード</strong>: 手軽ですが、電話番号の乗っ取りなどの注意点があります</li>"
      "<li><strong>セキュリティキー</strong>: 専用の機器を使う方法</li><li><strong>バックアップコード</strong>: 端末をなくしたときの予備</li></ul>"
      "<h2>設定するときの注意</h2><ul><li>バックアップコードは、安全な場所に保管してください。</li><li>機種変更や紛失のときの復旧の方法を、事前に確認しておきましょう。</li>"
      "<li>メールアカウントなど、ほかの登録の入り口になるものから、優先して設定すると効果的です。</li></ul>"
      "<p class='note'>対応している方法や設定手順は、サービスごとに異なります。公式の案内で確認してください。</p>")

    terms = [("ビット(強さ)", "組み合わせの数の大きさを表す指標。1ビット増えると組み合わせは2倍"),
             ("文字の種類の数", "パスワードに使える文字の候補の数。英小文字のみなら26"),
             ("ランダム", "予測できない形で選ばれていること。人が思いつく文字列とは別物"),
             ("乱数生成器", "ランダムな値を作る仕組み。安全用途には、予測しにくい方式を使う"),
             ("使い回し", "複数のサービスで同じパスワードを使うこと"),
             ("パスワード管理ツール", "パスワードを保管し、入力を補助するソフトウェア"),
             ("二段階認証", "パスワードに加えて、別の確認を求める仕組み(多要素認証とも)"),
             ("バックアップコード", "認証用の端末が使えないときのための、予備のコード"),
             ("フィッシング", "本物そっくりの偽サイトなどで、入力情報をだまし取る手口"),
             ("棄却法", "範囲外の乱数を捨てて、文字の選ばれやすさの偏りを防ぐ方法")]
    trs = "".join(f"<tr><th>{esc(a)}</th><td>{esc(b)}</td></tr>" for a, b in terms)
    p("terms.html", "パスワードと認証の用語集",
      "ビット、ランダム、使い回し、二段階認証、バックアップコード、フィッシングなどの用語を短く説明します。",
      f"<h1>用語集</h1><table><tr><th>用語</th><th>意味</th></tr>{trs}</table><p><a href='basics.html'>基本の考え方</a></p>")

    p("faq.html", "パスワードのよくある質問",
      "記号は必要か、長さはどれくらいか、生成ツールは安全かなど、パスワードに関するよくある疑問に答えます。",
      "<h1>よくある質問</h1>"
      "<h2>記号は必ず入れるべきですか?</h2><p>記号を入れると文字の種類は増えますが、長さを伸ばす効果のほうが大きいことが多いです。サービスの規則に合わせつつ、長さを優先して考えるとよいでしょう。<a href='table.html'>早見表</a>で比べられます。</p>"
      "<h2>何文字にすればよいですか?</h2><p>サービスが許す範囲で、長めにするのが基本です。具体的な推奨は、公式の案内で確認してください。</p>"
      "<h2>この生成ツールの結果は安全ですか?</h2><p>ブラウザが提供する安全な乱数を使い、すべてブラウザの中で処理します。入力や結果は送信されません。ただし、端末が不正なソフトに感染しているなど、利用環境が安全でない場合は別です。</p>"
      "<h2>強さの計算が大きければ絶対に安全ですか?</h2><p>いいえ。ランダムに選んだ場合の理論値であり、サービス側の漏えいや、偽サイトへの入力といった別の危険は防げません。</p>"
      "<h2>定期的に変更すべきですか?</h2><p>方針は組織や機関によって異なります。漏えいが疑われるときは、すぐ変更してください。具体的な推奨は公式で確認してください。</p>"
      "<h2>入力した数字は送信されますか?</h2><p>いいえ。計算はブラウザの中だけで行われます。</p>")
