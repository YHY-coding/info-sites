"""時給・日給・月給・年収の換算ツール。
規約: META と build(page, write) を持つ。出力は docs/salary-converter/ 配下。"""
import html

META = dict(slug="salary-converter", name="時給・日給・月給・年収の換算ツール",
            desc="時給・日給・月給・年収を相互に換算し、賞与を含めた年収や2つの条件の時給換算比較を、ブラウザだけで計算できる無料ツール")
SITE = dict(name=META["name"], home="index.html")
NAV = [("相互換算", "convert.html"), ("年収から時給", "annual.html"), ("賞与込み年収", "bonus.html"), ("条件の比較", "compare.html"),
       ("式の解説", "formulas.html"), ("前提の置き方", "assumptions.html"), ("間違いやすい点", "pitfalls.html"), ("用語", "terms.html"), ("FAQ", "faq.html")]
DISC = ("本サイトの計算結果は概算・目安です。実際の給与は、就業規則・雇用契約・各種手当・控除などで決まります。"
        "金額や制度の細部は、雇用契約書や勤務先、公式の情報で確認してください。表示される金額は、特に断りがなければ税金などを引く前の額面です。"
        "入力した数値は、ブラウザの中だけで計算され、送信されません。")


def esc(s):
    return html.escape(s, quote=True)


# ---- Python側の基準実装(ブラウザ側JSと一致することを node で確認する) ----
# 前提: hpd=1日の労働時間, dpm=1か月の労働日数, mon=1年あたりの月数(通常12)
def hourly_to_all(h, hpd, dpm, mon):
    d = h * hpd
    m = d * dpm
    return dict(hourly=h, daily=d, monthly=m, annual=m * mon)


def daily_to_all(d, hpd, dpm, mon):
    return hourly_to_all(d / hpd, hpd, dpm, mon)


def monthly_to_all(m, hpd, dpm, mon):
    return hourly_to_all(m / dpm / hpd, hpd, dpm, mon)


def annual_to_all(a, hpd, dpm, mon):
    return hourly_to_all(a / mon / dpm / hpd, hpd, dpm, mon)


def annual_with_bonus(monthly, mon, bonus_months):
    return monthly * mon + monthly * bonus_months


def bonus_equiv_hourly(monthly, mon, bonus_months, hpd, dpm):
    return annual_with_bonus(monthly, mon, bonus_months) / mon / dpm / hpd


def diff_pct(a, b):
    return (a - b) / b * 100


# ---- ブラウザ側JS ----
CORE_JS = """
function hourlyToAll(h,hpd,dpm,mon){var d=h*hpd,m=d*dpm;return {hourly:h,daily:d,monthly:m,annual:m*mon}}
function dailyToAll(d,hpd,dpm,mon){return hourlyToAll(d/hpd,hpd,dpm,mon)}
function monthlyToAll(m,hpd,dpm,mon){return hourlyToAll(m/dpm/hpd,hpd,dpm,mon)}
function annualToAll(a,hpd,dpm,mon){return hourlyToAll(a/mon/dpm/hpd,hpd,dpm,mon)}
function annualWithBonus(m,mon,b){return m*mon+m*b}
function bonusEquivHourly(m,mon,b,hpd,dpm){return annualWithBonus(m,mon,b)/mon/dpm/hpd}
function diffPct(a,b){return (a-b)/b*100}
function fmt(x){if(!isFinite(x))return '-';return (Math.round(x*100)/100).toLocaleString('ja-JP',{maximumFractionDigits:2})}
function yen(x){return Math.round(x).toLocaleString('ja-JP')+'円'}
function $(id){return document.getElementById(id)}
function tbl(r){return '<table><tr><th>時給</th><td>'+yen(r.hourly)+'</td></tr><tr><th>日給</th><td>'+yen(r.daily)+'</td></tr><tr><th>月給</th><td>'+yen(r.monthly)+'</td></tr><tr><th>年収(賞与なし)</th><td><span class="big">'+yen(r.annual)+'</span></td></tr></table>'}
if(typeof module!=='undefined')module.exports={hourlyToAll:hourlyToAll,dailyToAll:dailyToAll,monthlyToAll:monthlyToAll,annualToAll:annualToAll,annualWithBonus:annualWithBonus,bonusEquivHourly:bonusEquivHourly,diffPct:diffPct};
"""

CONVERT_JS = """
if(typeof document!=='undefined'){
function run(){var v=parseFloat($('v').value),k=$('k').value,hpd=parseFloat($('hpd').value),dpm=parseFloat($('dpm').value),mon=parseFloat($('mon').value);
if(!(v>=0)||!(hpd>0)||!(dpm>0)||!(mon>0)){$('out').textContent='金額と、0より大きい労働時間・日数・月数を入力してください';return}
var f={h:hourlyToAll,d:dailyToAll,m:monthlyToAll,a:annualToAll}[k];
$('out').innerHTML=tbl(f(v,hpd,dpm,mon))}
$('btn').onclick=run;run()}
"""

ANNUAL_JS = """
if(typeof document!=='undefined'){
function run(){var a=parseFloat($('a').value),hpd=parseFloat($('hpd').value),dpm=parseFloat($('dpm').value),mon=parseFloat($('mon').value);
if(!(a>=0)||!(hpd>0)||!(dpm>0)||!(mon>0)){$('out').textContent='年収と、0より大きい労働時間・日数・月数を入力してください';return}
var r=annualToAll(a,hpd,dpm,mon);
$('out').innerHTML='時給換算は <span class="big">'+yen(r.hourly)+'</span><br>'+tbl(r)}
$('btn').onclick=run;run()}
"""

BONUS_JS = """
if(typeof document!=='undefined'){
function run(){var m=parseFloat($('m').value),mon=parseFloat($('mon').value),b=parseFloat($('b').value),hpd=parseFloat($('hpd').value),dpm=parseFloat($('dpm').value);
if(!(m>=0)||!(mon>0)||!(b>=0)||!(hpd>0)||!(dpm>0)){$('out').textContent='入力を確認してください(賞与は0以上のか月数)';return}
$('out').innerHTML='<table><tr><th>月給のみの年収</th><td>'+yen(m*mon)+'</td></tr><tr><th>賞与(月給'+fmt(b)+'か月分)</th><td>'+yen(m*b)+'</td></tr><tr><th>賞与込みの年収</th><td><span class="big">'+yen(annualWithBonus(m,mon,b))+'</span></td></tr><tr><th>時給換算</th><td>'+yen(bonusEquivHourly(m,mon,b,hpd,dpm))+'</td></tr></table>'}
$('btn').onclick=run;run()}
"""

CMP_JS = """
if(typeof document!=='undefined'){
function run(){var h=parseFloat($('h').value),m=parseFloat($('m').value),hpd=parseFloat($('hpd').value),dpm=parseFloat($('dpm').value),mon=parseFloat($('mon').value);
if(!(h>0)||!(m>=0)||!(hpd>0)||!(dpm>0)||!(mon>0)){$('out').textContent='入力を確認してください(時給は0より大きい数)';return}
var mh=monthlyToAll(m,hpd,dpm,mon).hourly,d=diffPct(mh,h);
$('out').innerHTML='<table><tr><th>A: 時給</th><td>'+yen(h)+'</td></tr><tr><th>B: 月給の時給換算</th><td>'+yen(mh)+'</td></tr><tr><th>BのAに対する差</th><td><span class="big">'+fmt(d)+' %</span></td></tr></table><p class="note">'+(d>0?'この前提では、Bのほうが時給換算で高くなります。':d<0?'この前提では、Aのほうが時給換算で高くなります。':'この前提では同じです。')+'</p>'}
$('btn').onclick=run;run()}
"""


def script(extra):
    return f"<script>{CORE_JS}{extra}</script>"


COMMON_INPUTS = ("<label>1日の労働時間(時間) <input id='hpd' type='number' value='8' min='0' step='any'></label><br>"
                 "<label>1か月の労働日数(日) <input id='dpm' type='number' value='20' min='0' step='any'></label><br>"
                 "<label>1年の給与月数(か月) <input id='mon' type='number' value='12' min='0' step='any'></label><br>")


def build(page, write):
    slug = META["slug"]
    p = lambda path, title, desc, body: page(SITE, f"{slug}/{path}", title, desc, body, NAV, DISC)

    p("index.html", "時給・日給・月給・年収の換算ツール|相互換算と時給比較",
      "時給・日給・月給・年収を相互に換算し、賞与込みの年収や2つの条件の時給換算比較をブラウザだけで計算できます。",
      "<h1>時給・日給・月給・年収の換算ツール</h1><p>働き方や求人の条件を、同じ物差し(時給など)にそろえて見るための計算ツールと解説です。入力した数字は、ブラウザの中だけで計算され、送信されません。</p>"
      "<div class='card'><a href='convert.html'><strong>相互換算</strong></a><br>時給・日給・月給・年収のどれかから、ほかを求める</div>"
      "<div class='card'><a href='annual.html'><strong>年収から時給</strong></a><br>年収を時給に直して見る</div>"
      "<div class='card'><a href='bonus.html'><strong>賞与込みの年収</strong></a><br>月給と賞与の月数から年収と時給換算を求める</div>"
      "<div class='card'><a href='compare.html'><strong>条件の比較</strong></a><br>時給の求人と月給の求人を、時給換算で比べる</div>"
      "<h2>解説</h2><ul class='links'><li><a href='formulas.html'>式の解説</a></li><li><a href='assumptions.html'>前提の置き方</a></li>"
      "<li><a href='pitfalls.html'>間違いやすい点</a></li><li><a href='terms.html'>用語集</a></li><li><a href='faq.html'>よくある質問</a></li></ul>")

    p("convert.html", "時給・日給・月給・年収の相互換算",
      "時給、日給、月給、年収のどれかを入力して、ほかの3つを求めます。労働時間や日数は自分で設定できます。",
      "<h1>時給・日給・月給・年収の相互換算</h1><p>入力した金額の種類を選び、働き方の前提を設定してください。初期値は説明用の例です。</p>"
      "<div class='card'><label>金額(円) <input id='v' type='number' value='1500' min='0' step='any'></label><br>"
      "<label>入力した金額は <select id='k'><option value='h'>時給</option><option value='d'>日給</option><option value='m'>月給</option><option value='a'>年収</option></select></label><br>"
      + COMMON_INPUTS + "<br><button id='btn'>換算する</button></div><div id='out' class='card'></div>"
      "<p class='note'>額面(税金などを引く前)の換算です。手取りではありません。前提の置き方は<a href='assumptions.html'>こちら</a>。</p>" + script(CONVERT_JS))

    p("annual.html", "年収から時給への換算",
      "年収を、1日の労働時間と労働日数から時給に換算します。",
      "<h1>年収から時給への換算</h1><p>年収を、働く時間で割った1時間あたりの金額に直します。</p>"
      "<div class='card'><label>年収(円) <input id='a' type='number' value='3600000' min='0' step='any'></label><br>"
      + COMMON_INPUTS + "<br><button id='btn'>換算する</button></div><div id='out' class='card'></div>"
      "<p class='note'>残業や休日出勤の時間、有給休暇の扱いで実際の時給感は変わります。<a href='pitfalls.html'>間違いやすい点</a>も参照してください。</p>" + script(ANNUAL_JS))

    p("bonus.html", "賞与込みの年収の計算",
      "月給と賞与(月給の何か月分か)から、賞与込みの年収と時給換算を計算します。",
      "<h1>賞与込みの年収の計算</h1><p>賞与を「月給の何か月分」で入力すると、年収と時給換算が分かります。</p>"
      "<div class='card'><label>月給(円) <input id='m' type='number' value='250000' min='0' step='any'></label><br>"
      "<label>賞与(月給の何か月分) <input id='b' type='number' value='2' min='0' step='any'></label><br>"
      + COMMON_INPUTS + "<br><button id='btn'>計算する</button></div><div id='out' class='card'></div>"
      "<p class='note'>賞与の有無や金額は、会社の規定や業績で決まります。支給が約束されていない場合は、年収に含めない見方もあります。契約書や就業規則で確認してください。</p>" + script(BONUS_JS))

    p("compare.html", "時給の求人と月給の求人の比較",
      "時給制の条件と月給制の条件を、時給換算で比べて、差を割合で表示します。",
      "<h1>時給の求人と月給の求人の比較</h1><p>Aは時給制、Bは月給制として、Bの月給を時給に換算してAと比べます。</p>"
      "<div class='card'><label>A: 時給(円) <input id='h' type='number' value='1500' min='0' step='any'></label><br>"
      "<label>B: 月給(円) <input id='m' type='number' value='250000' min='0' step='any'></label><br>"
      + COMMON_INPUTS + "<br><button id='btn'>比べる</button></div><div id='out' class='card'></div>"
      "<p class='note'>交通費、福利厚生、休日数、仕事内容、将来性など、金額以外の条件も大切です。数字だけで決めないでください。</p>" + script(CMP_JS))

    p("formulas.html", "時給・日給・月給・年収の換算式",
      "時給、日給、月給、年収を結ぶ式と、計算例をまとめました。",
      "<h1>換算式</h1><p>1日の労働時間を<strong>h</strong>、1か月の労働日数を<strong>d</strong>、1年の給与月数を<strong>n</strong>(通常は12)とします。</p>"
      "<h2>基本の式</h2><ol><li><strong>日給 = 時給 × h</strong></li><li><strong>月給 = 日給 × d</strong></li><li><strong>年収 = 月給 × n</strong>(賞与なし)</li></ol>"
      "<h2>逆向きの式</h2><ol><li>月給 = 年収 ÷ n</li><li>日給 = 月給 ÷ d</li><li>時給 = 日給 ÷ h</li></ol>"
      "<h2>計算例(説明用の数字)</h2><p>時給1,500円、1日8時間、月20日、12か月なら、日給12,000円、月給240,000円、年収2,880,000円です。</p>"
      "<h2>賞与がある場合</h2><p>年収 = 月給 × n + 賞与。賞与を月給の何か月分かで表すなら、月給 × (n + その月数)です。</p>"
      "<p><a href='convert.html'>相互換算</a> / <a href='bonus.html'>賞与込みの年収</a></p>")

    p("assumptions.html", "換算するときの前提の置き方",
      "1日の労働時間、月の労働日数、給与月数など、換算の前に決めておく前提と、その考え方を整理しました。",
      "<h1>換算するときの前提の置き方</h1><p>換算の結果は、置いた前提で大きく変わります。比べるときは、前提をそろえることが大切です。</p>"
      "<h2>1日の労働時間</h2><p>契約上の所定労働時間を使うのが基本です。休憩時間が含まれるかどうかも確認してください。</p>"
      "<h2>1か月の労働日数</h2><p>カレンダーや会社の休日によって月ごとに違います。目安として、平均的な日数を置くことが多いです。実際の日数は勤務先のカレンダーで確認してください。</p>"
      "<h2>1年の給与月数</h2><p>毎月払いなら12か月です。年俸を何回かに分けて払う場合などは、契約書で確認してください。</p>"
      "<h2>残業・手当の扱い</h2><p>固定の手当を月給に含めるか、残業代を含めるかで、時給換算は変わります。比べる相手と同じルールにそろえましょう。</p>"
      "<p><a href='convert.html'>相互換算で試す</a></p>")

    p("pitfalls.html", "給与の換算で間違いやすい点",
      "額面と手取りの混同、前提の不一致、賞与や手当の扱い、休みの数の違いなど、換算でよくある間違いをまとめました。",
      "<h1>間違いやすい点</h1>"
      "<h2>1. 額面と手取りを混ぜる</h2><p>このサイトの結果は、税金や保険料を引く前の額面です。手取りと比べてはいけません。</p>"
      "<h2>2. 労働時間の前提がそろっていない</h2><p>1日7時間の仕事と8時間の仕事は、同じ月給でも時給換算が違います。</p>"
      "<h2>3. 休日数の違いを無視する</h2><p>年間の休日が違うと、労働日数が変わり、時給換算も変わります。</p>"
      "<h2>4. 賞与や手当を入れ忘れる、または確定扱いにする</h2><p>支給の有無や額が約束されているかを確認してください。</p>"
      "<h2>5. 通勤や準備にかかる時間を考えない</h2><p>拘束される時間全体で見ると、実質の時給感は変わることがあります。</p>"
      "<h2>6. 時給が高い=条件がよい、と決めつける</h2><p>契約期間、働ける時間、福利厚生なども含めて判断しましょう。</p>")

    terms = [("額面", "税金や社会保険料などを引く前の金額"), ("手取り", "税金や保険料などを引いたあとに受け取る金額"),
             ("時給制", "働いた時間に応じて給与を計算する方式"), ("月給制", "月ごとに決まった額を支払う方式"),
             ("年俸", "年単位で金額を決める方式。支払いは複数回に分けることが多い"), ("賞与", "月々の給与とは別に支払われる給与。支給の有無や額は会社の規定による"),
             ("所定労働時間", "契約や就業規則で決められた、1日などの労働時間"), ("時給換算", "月給や年収を、働く時間で割って1時間あたりに直すこと")]
    trs = "".join(f"<tr><th>{esc(a)}</th><td>{esc(b)}</td></tr>" for a, b in terms)
    p("terms.html", "給与換算の用語集|額面・手取り・時給換算",
      "額面、手取り、時給制、月給制、年俸、賞与、所定労働時間などの用語を短く説明します。",
      f"<h1>給与換算の用語集</h1><table><tr><th>用語</th><th>意味</th></tr>{trs}</table><p><a href='formulas.html'>式の解説</a></p>")

    p("faq.html", "給与換算のよくある質問",
      "月給から時給を出す方法、賞与の扱い、前提の決め方、手取りとの違いなど、よくある疑問に答えます。",
      "<h1>よくある質問</h1>"
      "<h2>月給から時給はどう出しますか?</h2><p>月給 ÷ 月の労働日数 ÷ 1日の労働時間です。<a href='convert.html'>相互換算</a>が使えます。</p>"
      "<h2>賞与は年収に入れるべきですか?</h2><p>支給が約束されているかによります。<a href='bonus.html'>賞与込みの年収</a>で、ありとなしの両方を見比べるとよいでしょう。</p>"
      "<h2>手取りは分かりますか?</h2><p>このサイトは額面の換算のみで、手取りは計算しません。税や保険料の細部は、公式の情報や勤務先で確認してください。</p>"
      "<h2>労働日数はいくつにすべきですか?</h2><p>勤務先の休日カレンダーに合わせるのが確実です。目安の数字でも、比べる相手と同じ前提にそろえれば比較はできます。</p>"
      "<h2>入力した数字は送信されますか?</h2><p>いいえ。計算はブラウザの中だけで行われます。</p>")
