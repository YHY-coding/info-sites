"""JSON整形・検証ツールとJSON入門。
規約: META と build(page, write) を持つ。出力は docs/json-tools/ 配下。"""
import html
import json

META = dict(slug="json-tools", name="JSON整形・検証ツールとJSON入門",
            desc="ブラウザの中だけでJSONを整形・圧縮・検証し、構造(深さ・件数)を数えられる無料ツールと、JSONの書き方・よくあるエラーの解説")
SITE = dict(name=META["name"], home="index.html")
NAV = [("整形・圧縮", "format.html"), ("検証・構造", "validate.html"), ("JSON入門", "basics.html"), ("データの型", "types.html"),
       ("よくあるエラー", "errors.html"), ("JavaScriptとの違い", "vs-js.html"), ("使われ方", "usage.html"), ("用語", "terms.html"), ("FAQ", "faq.html")]
DISC = ("本サイトの結果は概算・目安です。入力が正しいJSONかどうかの判定や整形の結果は、利用するシステムや言語の実装と細部で異なることがあります。"
        "実際の仕様や運用ルールは、公式の仕様書や各サービスの案内で確認してください。"
        "整形も検証も、ブラウザの中だけで行われ、入力した内容は送信されません。")


def esc(s):
    return html.escape(s, quote=True)


# ---- Python側の基準実装(ブラウザ側JSと一致することを node で確認する) ----
def format_json(text, indent, sort_keys):
    """indent: 0なら圧縮、1以上ならその空白数、-1ならタブ。"""
    v = json.loads(text)
    if indent == 0:
        return json.dumps(v, ensure_ascii=False, sort_keys=sort_keys, separators=(",", ":"))
    ind = "\t" if indent == -1 else indent
    return json.dumps(v, ensure_ascii=False, sort_keys=sort_keys, indent=ind, separators=(",", ": "))


def stats(v):
    """深さ: 値そのものは0、空でも配列/オブジェクトは1、入れ子ごとに+1。"""
    s = dict(depth=0, objects=0, arrays=0, strings=0, numbers=0, booleans=0, nulls=0, keys=0)

    def walk(x, d):
        s["depth"] = max(s["depth"], d)
        if isinstance(x, dict):
            s["objects"] += 1
            s["keys"] += len(x)
            s["depth"] = max(s["depth"], d + 1)
            for k in x:
                walk(x[k], d + 1)
        elif isinstance(x, list):
            s["arrays"] += 1
            s["depth"] = max(s["depth"], d + 1)
            for e in x:
                walk(e, d + 1)
        elif isinstance(x, bool):
            s["booleans"] += 1
        elif x is None:
            s["nulls"] += 1
        elif isinstance(x, str):
            s["strings"] += 1
        else:
            s["numbers"] += 1
    walk(v, 0)
    return s


def stats_text(text):
    return stats(json.loads(text))


# ---- ブラウザ側JS ----
CORE_JS = """
function sortDeep(v){if(Array.isArray(v))return v.map(sortDeep);if(v&&typeof v==='object'){var o={},ks=Object.keys(v).sort();for(var i=0;i<ks.length;i++)o[ks[i]]=sortDeep(v[ks[i]]);return o}return v}
function formatJson(text,indent,sortKeys){var v=JSON.parse(text);if(sortKeys)v=sortDeep(v);if(indent===0)return JSON.stringify(v);return JSON.stringify(v,null,indent===-1?'\\t':indent)}
function stats(v){var s={depth:0,objects:0,arrays:0,strings:0,numbers:0,booleans:0,nulls:0,keys:0};
function walk(x,d){if(d>s.depth)s.depth=d;
if(Array.isArray(x)){s.arrays++;if(d+1>s.depth)s.depth=d+1;for(var i=0;i<x.length;i++)walk(x[i],d+1)}
else if(x===null){s.nulls++}
else if(typeof x==='object'){s.objects++;var ks=Object.keys(x);s.keys+=ks.length;if(d+1>s.depth)s.depth=d+1;for(var j=0;j<ks.length;j++)walk(x[ks[j]],d+1)}
else if(typeof x==='string'){s.strings++}
else if(typeof x==='boolean'){s.booleans++}
else{s.numbers++}}
walk(v,0);return s}
function statsText(text){return stats(JSON.parse(text))}
function $(id){return document.getElementById(id)}
function escHtml(t){return String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')}
if(typeof module!=='undefined')module.exports={formatJson:formatJson,statsText:statsText};
"""

FMT_JS = """
if(typeof document!=='undefined'){
function run(mode){var t=$('in').value;
if(t.trim()===''){$('out').textContent='JSONを入力してください';return}
var ind=mode==='min'?0:parseInt($('ind').value,10);
try{var r=formatJson(t,ind,$('sk').checked);$('out').innerHTML='<pre>'+escHtml(r)+'</pre><p class="note">文字数: '+r.length+'(入力は'+t.length+'文字)</p>'}
catch(e){$('out').innerHTML='<p class="note">JSONとして読み取れませんでした: '+escHtml(e.message)+'<br>よくある原因は<a href="errors.html">よくあるエラー</a>を見てください。</p>'}}
$('btn').onclick=function(){run('fmt')};$('btn2').onclick=function(){run('min')};}
"""

VAL_JS = """
if(typeof document!=='undefined'){
function run(){var t=$('in').value;
if(t.trim()===''){$('out').textContent='JSONを入力してください';return}
try{var s=statsText(t);
$('out').innerHTML='<p><strong>正しいJSONとして読み取れました。</strong></p><table><tr><th>入れ子の深さ</th><td>'+s.depth+'</td></tr><tr><th>オブジェクトの数</th><td>'+s.objects+'</td></tr><tr><th>配列の数</th><td>'+s.arrays+'</td></tr><tr><th>キーの総数</th><td>'+s.keys+'</td></tr><tr><th>文字列の数</th><td>'+s.strings+'</td></tr><tr><th>数値の数</th><td>'+s.numbers+'</td></tr><tr><th>真偽値の数</th><td>'+s.booleans+'</td></tr><tr><th>nullの数</th><td>'+s.nulls+'</td></tr></table>'}
catch(e){$('out').innerHTML='<p><strong>JSONとして読み取れませんでした。</strong></p><p class="note">'+escHtml(e.message)+'</p><p><a href="errors.html">よくあるエラー</a>の一覧と見比べてください。</p>'}}
$('btn').onclick=run;}
"""

SAMPLE = '{"name":"sample","tags":["a","b"],"size":{"w":3,"h":4.5},"ok":true,"memo":null}'


def script(extra):
    return f"<script>{CORE_JS}{extra}</script>"


def build(page, write):
    slug = META["slug"]
    p = lambda path, title, desc, body: page(SITE, f"{slug}/{path}", title, desc, body, NAV, DISC)
    sample = esc(SAMPLE)

    p("index.html", "JSON整形・検証ツールとJSON入門",
      "ブラウザの中だけでJSONを整形・圧縮・検証できます。JSONの書き方、データの型、よくあるエラーも解説します。",
      "<h1>JSON整形・検証ツールとJSON入門</h1><p>JSONを読みやすく整える、短く圧縮する、正しいか確かめる、といった作業と、JSONそのものの解説をまとめたサイトです。処理はすべてブラウザの中で行われ、入力は外部に送信されません。</p>"
      "<div class='card'><a href='format.html'><strong>整形・圧縮</strong></a><br>インデントをそろえて読みやすくする/空白を取って短くする</div>"
      "<div class='card'><a href='validate.html'><strong>検証・構造</strong></a><br>正しいJSONか確かめ、深さや件数を数える</div>"
      "<h2>解説</h2><ul class='links'><li><a href='basics.html'>JSON入門</a></li><li><a href='types.html'>JSONのデータの型</a></li><li><a href='errors.html'>よくあるエラーと直し方</a></li>"
      "<li><a href='vs-js.html'>JavaScriptのオブジェクトとの違い</a></li><li><a href='usage.html'>JSONの使われ方</a></li><li><a href='terms.html'>用語集</a></li><li><a href='faq.html'>よくある質問</a></li></ul>")

    p("format.html", "JSON整形・圧縮ツール|ブラウザ内で処理",
      "JSONのインデントをそろえて読みやすくしたり、空白を取って圧縮したりします。キーの並べ替えもできます。入力は送信されません。",
      "<h1>JSON整形・圧縮</h1><p>JSONを貼り付けて、ボタンを押してください。入力した内容は、この画面の中だけで処理されます。</p>"
      "<style>textarea{width:100%;min-height:9rem;font-family:ui-monospace,Menlo,Consolas,monospace}pre{white-space:pre-wrap;word-break:break-all;overflow:auto}</style>"
      f"<div class='card'><textarea id='in' aria-label='JSON'>{sample}</textarea><br>"
      "<label>インデント <select id='ind'><option value='2'>空白2つ</option><option value='4'>空白4つ</option><option value='-1'>タブ</option></select></label> "
      "<label><input id='sk' type='checkbox'> キーを名前順に並べ替える</label><br><br>"
      "<button id='btn'>整形する</button> <button id='btn2'>圧縮する</button></div><div id='out' class='card'></div>"
      "<p class='note'>数字だけで書かれたキー(例: \"10\")を含むと、ブラウザの仕様上、並びが変わることがあります。数値の細かい桁(非常に大きい数や小数の桁)の扱いも、環境によって異なります。重要なデータは元のファイルと見比べてください。</p>"
      + script(FMT_JS))

    p("validate.html", "JSON検証・構造カウントツール",
      "入力したJSONが正しいか確かめ、入れ子の深さ・オブジェクトや配列の数・キーの総数などを数えます。",
      "<h1>JSON検証・構造</h1><p>JSONを貼り付けて「検証する」を押すと、正しく読み取れるかを判定し、構造の概要を数えます。</p>"
      "<style>textarea{width:100%;min-height:9rem;font-family:ui-monospace,Menlo,Consolas,monospace}</style>"
      f"<div class='card'><textarea id='in' aria-label='JSON'>{sample}</textarea><br><br><button id='btn'>検証する</button></div><div id='out' class='card'></div>"
      "<p class='note'>「入れ子の深さ」は、値そのものを0とし、配列やオブジェクト(空でも)に入るごとに1ずつ増やして数えています。エラーの文言はブラウザごとに異なります。</p>"
      + script(VAL_JS))

    p("basics.html", "JSON入門|書き方の基本",
      "JSONとは何か、基本の書き方、ルールを、サンプルを使って初心者向けに解説します。",
      "<h1>JSON入門</h1>"
      "<p>JSON(ジェイソン)は、データを文字で表すための書式です。人が読めて、プログラムでも扱いやすいため、データのやり取りや設定ファイルで広く使われています。</p>"
      "<h2>基本の形</h2><pre>{\n  \"name\": \"sample\",\n  \"tags\": [\"a\", \"b\"],\n  \"size\": { \"w\": 3, \"h\": 4.5 },\n  \"ok\": true,\n  \"memo\": null\n}</pre>"
      "<h2>ルール</h2><ul><li>全体は、値が1つです。多くの場合、波かっこ <code>{ }</code> のオブジェクトか、角かっこ <code>[ ]</code> の配列です。</li>"
      "<li>オブジェクトは「キー: 値」の組をカンマで区切って並べます。</li>"
      "<li>キーは、必ずダブルクォート <code>\"</code> で囲んだ文字列です。</li>"
      "<li>文字列は、ダブルクォートで囲みます。シングルクォートは使えません。</li>"
      "<li>要素の最後にカンマを付けてはいけません。</li>"
      "<li>コメントは書けません。</li></ul>"
      "<p>型の種類は<a href='types.html'>JSONのデータの型</a>、間違えやすい点は<a href='errors.html'>よくあるエラー</a>で説明します。書いたものは<a href='validate.html'>検証ツール</a>で確かめられます。</p>"
      "<p class='note'>正式な仕様の細部は、公式の仕様書で確認してください。</p>")

    p("types.html", "JSONのデータの型一覧",
      "文字列・数値・真偽値・null・配列・オブジェクトの6種類のデータの型と、書き方の例をまとめました。",
      "<h1>JSONのデータの型</h1><p>JSONの値は、次の6種類です。</p>"
      "<table><tr><th>型</th><th>例</th><th>説明</th></tr>"
      "<tr><th>文字列</th><td><code>\"こんにちは\"</code></td><td>ダブルクォートで囲む</td></tr>"
      "<tr><th>数値</th><td><code>12</code> <code>-3.5</code> <code>1e3</code></td><td>引用符なし。整数も小数も同じ「数値」</td></tr>"
      "<tr><th>真偽値</th><td><code>true</code> <code>false</code></td><td>小文字で書く</td></tr>"
      "<tr><th>null</th><td><code>null</code></td><td>「値がない」ことを表す</td></tr>"
      "<tr><th>配列</th><td><code>[1, 2, 3]</code></td><td>値を順番に並べる</td></tr>"
      "<tr><th>オブジェクト</th><td><code>{\"a\": 1}</code></td><td>キーと値の組の集まり</td></tr></table>"
      "<h2>書けないもの</h2><ul><li>日付専用の型はありません。文字列や数値で表し、取り決めに従って読み書きします。</li>"
      "<li>NaNや無限大など、数ではない値は書けません。</li>"
      "<li>未定義(undefined)や、関数も書けません。</li></ul>"
      "<h2>入れ子</h2><p>配列やオブジェクトの中に、さらに配列やオブジェクトを入れられます。入れ子の深さは<a href='validate.html'>検証ツール</a>で数えられます。</p>"
      "<h2>数値の注意</h2><p>非常に大きな整数や、桁数の多い小数は、読み込む側の言語によって丸められることがあります。正確さが必要なときは、文字列として扱う取り決めを検討します。</p>")

    errs = [("最後の要素のあとにカンマがある", "<code>[1, 2, ]</code>", "最後のカンマを消す"),
            ("キーにダブルクォートが付いていない", "<code>{name: 1}</code>", "<code>{\"name\": 1}</code> のように囲む"),
            ("シングルクォートで囲んでいる", "<code>{'a': 'b'}</code>", "ダブルクォートに直す"),
            ("コメントを書いている", "<code>// メモ</code>", "コメントは取り除く"),
            ("かっこの閉じ忘れ・数が合わない", "<code>{\"a\": [1, 2}</code>", "開きと閉じの対応を確認する"),
            ("文字列の中の改行・引用符", "<code>\"a\"b\"</code>", "引用符は <code>\\\"</code>、改行は <code>\\n</code> と書く"),
            ("値の区切りのカンマ忘れ", "<code>{\"a\": 1 \"b\": 2}</code>", "組と組の間にカンマを入れる"),
            ("数値の先頭にゼロ・プラス", "<code>007</code> <code>+5</code>", "<code>7</code> <code>5</code> のように書く"),
            ("TrueやNULLなど大文字", "<code>True</code> <code>NULL</code>", "<code>true</code> <code>null</code> と小文字にする")]
    trs = "".join(f"<tr><th>{a}</th><td>{b}</td><td>{c}</td></tr>" for a, b, c in errs)
    p("errors.html", "JSONのよくあるエラーと直し方",
      "末尾のカンマ、クォートの間違い、かっこの対応など、JSONが読み込めない代表的な原因と直し方を一覧にしました。",
      "<h1>よくあるエラーと直し方</h1><p>JSONが読み込めないときの、代表的な原因です。エラーの文言は環境によって違いますが、原因はほとんどが次のどれかです。</p>"
      f"<table><tr><th>原因</th><th>悪い例</th><th>直し方</th></tr>{trs}</table>"
      "<h2>探し方のコツ</h2><ul><li>エラーが示す位置の、少し手前に原因があることも多いです。</li><li>長いデータは、半分ずつ分けて<a href='validate.html'>検証</a>すると、場所を絞れます。</li>"
      "<li>コピーしたときに、全角の記号や引用符(” など)が混ざっていないか確認します。</li></ul>"
      "<p class='note'>エラー文言や位置の表示は、使う環境によって異なります。</p>")

    p("vs-js.html", "JSONとJavaScriptのオブジェクトの違い",
      "JSONはJavaScriptのオブジェクトの書き方に似ていますが、別の規則です。違いを表にまとめました。",
      "<h1>JavaScriptのオブジェクトとの違い</h1><p>JSONは、JavaScriptのオブジェクトの書き方をもとにしていますが、別物です。JSONは「文字で表したデータ」で、より厳しい規則があります。</p>"
      "<table><tr><th>項目</th><th>JSON</th><th>JavaScriptのオブジェクト</th></tr>"
      "<tr><th>キーの引用符</th><td>必須(ダブルクォート)</td><td>省略できる場合がある</td></tr>"
      "<tr><th>文字列の引用符</th><td>ダブルクォートのみ</td><td>シングルやバッククォートも使える</td></tr>"
      "<tr><th>末尾のカンマ</th><td>不可</td><td>書ける場合がある</td></tr>"
      "<tr><th>コメント</th><td>不可</td><td>書ける</td></tr>"
      "<tr><th>関数・undefined</th><td>不可</td><td>値にできる</td></tr></table>"
      "<h2>変換の考え方</h2><p>JavaScriptでは、JSONの文字列からデータを作る操作(パース)と、データからJSONの文字列を作る操作(文字列化)が用意されています。ほかの言語にも、同じ役目の機能が備わっていることが一般的です。</p>"
      "<p class='note'>具体的な関数名や挙動は、使う言語の公式の資料で確認してください。</p>")

    p("usage.html", "JSONの使われ方",
      "Webのデータのやり取り、設定ファイル、データの保存など、JSONが使われる代表的な場面を紹介します。",
      "<h1>JSONの使われ方</h1>"
      "<h2>Webでのデータのやり取り</h2><p>サーバーとブラウザ、サービス同士の間で、データを受け渡す形式としてよく使われます。</p>"
      "<h2>設定ファイル</h2><p>アプリや開発ツールの設定を、JSON形式のファイルに書くことがあります。ただし、コメントが書けないため、別の形式を選ぶ場合もあります。</p>"
      "<h2>データの保存・書き出し</h2><p>アプリの状態や一覧データを、テキストとして保存・書き出す用途にも使われます。</p>"
      "<h2>整形と圧縮の使い分け</h2><ul><li><strong>整形</strong>: 人が読む・直すとき。インデントで構造が見やすい。</li><li><strong>圧縮</strong>: 機械同士でやり取りするとき。空白がなく、文字数が少ない。</li></ul>"
      "<p><a href='format.html'>整形・圧縮ツール</a>で、どちらも試せます。</p>"
      "<h2>扱うときの注意</h2><ul><li>個人情報や秘密の情報を含むデータは、扱いに注意してください。本サイトのツールは送信しませんが、ほかのサイトに貼り付ける場合は、その運営者の方針を確認しましょう。</li>"
      "<li>受け取ったJSONを、そのまま信用しないことが大切です。型や範囲の確認を行いましょう。</li></ul>")

    terms = [("JSON", "データを文字で表す書式。人にも機械にも扱いやすい"),
             ("オブジェクト", "キーと値の組の集まり。波かっこで書く"),
             ("配列", "値を順番に並べたもの。角かっこで書く"),
             ("キー", "オブジェクトの中の、値の名前。ダブルクォートで囲んだ文字列"),
             ("パース", "文字のJSONから、プログラムで扱えるデータを作ること"),
             ("文字列化(シリアライズ)", "プログラムのデータを、JSONの文字に変えること"),
             ("整形", "インデントや改行を入れて、読みやすくすること"),
             ("圧縮(ミニファイ)", "不要な空白や改行を取り除いて、短くすること"),
             ("入れ子", "値の中に、さらに配列やオブジェクトが入っている構造"),
             ("エスケープ", "引用符や改行などを、バックスラッシュを使った特別な書き方で表すこと")]
    trs = "".join(f"<tr><th>{esc(a)}</th><td>{esc(b)}</td></tr>" for a, b in terms)
    p("terms.html", "JSONの用語集",
      "オブジェクト、配列、キー、パース、整形、圧縮、エスケープなど、JSONで使う用語を短く説明します。",
      f"<h1>用語集</h1><table><tr><th>用語</th><th>意味</th></tr>{trs}</table><p><a href='basics.html'>JSON入門</a></p>")

    p("faq.html", "JSONのよくある質問",
      "コメントは書けるか、整形で内容は変わるか、入力は送信されるかなど、JSONに関するよくある疑問に答えます。",
      "<h1>よくある質問</h1>"
      "<h2>JSONにコメントは書けますか?</h2><p>標準の書き方では書けません。説明が必要なときは、別の項目(例: 説明用のキー)に入れるなどの方法があります。</p>"
      "<h2>整形すると内容は変わりますか?</h2><p>空白や改行が変わるだけで、データの意味は変わりません。ただし、キーの並べ替えを選んだ場合は、キーの順序が変わります。</p>"
      "<h2>キーの順序に意味はありますか?</h2><p>仕様上、オブジェクトのキーの順序に意味はないものとして扱うのが一般的です。順序が大事なら、配列を使います。</p>"
      "<h2>同じキーを2回書くとどうなりますか?</h2><p>実装によって扱いが異なる場合があるため、避けるのが安全です。</p>"
      "<h2>日本語はそのまま書けますか?</h2><p>書けます。文字コードは、通常、UTF-8を使います。</p>"
      "<h2>入力したJSONは送信されますか?</h2><p>いいえ。処理はブラウザの中だけで行われます。</p>"
      "<h2>エラーの場所がわかりません</h2><p><a href='errors.html'>よくあるエラー</a>を確認し、データを分割して<a href='validate.html'>検証</a>してみてください。</p>")
