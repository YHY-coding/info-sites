"""AWS 追加単元(2026-12-01 週次)。独自の言い回しで作成。"""

META = dict(append_to="aws")
DOMAINS = {}

UNITS = [
    ("aws-ai-services-overview", "Rekognition・Comprehend・Polly・Transcribe・Translateの使い分け", 3,
     "AWSには、機械学習の知識がなくても使える、目的別のAIサービスがある。画像はRekognition、文章の分析はComprehend、音声合成はPolly、音声の文字起こしはTranscribe、翻訳はTranslateと対応づける。",
     "専門の通訳や速記者に、仕事ごとに頼むようなもの。画像を見てもらう人、文章を読み解く人、読み上げる人、聞き取って書き起こす人、言語を訳す人が、それぞれ別にいる。",
     ["Amazon Rekognitionは、画像や動画の中の物体、人の顔、文字などを分析するサービス",
      "Amazon Comprehendは、文章を分析して、感情の傾向、重要な語句、言語の判定などをするサービス(自然言語処理)",
      "Amazon Pollyは、文章を自然な音声に変換する、音声合成のサービス",
      "Amazon Transcribeは、音声を文字に変換する、文字起こしのサービス",
      "Amazon Translateは、文章を別の言語に翻訳するサービス",
      "どれも、モデルを自分で作らず、APIで呼び出して使える。モデルを自分で作って運用したいときは、SageMakerが候補になる",
      "利用できる機能や対応言語、料金は、変わりやすいため公式で確認する。顔の分析など、個人に関わる使い方では、利用方針や規則の確認も必要"],
     ["「画像=Rekognition」「文章の分析=Comprehend」「音声合成=Polly」「文字起こし=Transcribe」「翻訳=Translate」と、入力と出力で対応づける",
      "自分でモデルを作るならSageMaker、既製のAI機能を使うなら目的別サービス、と区別する"],
     [("aws-sagemaker-overview", "SageMakerの概要"), ("aws-bedrock-genai", "Bedrockの概要と生成AI")],
     [("音声を文字に変換する、文字起こしのAWSサービスは。", "Amazon Transcribe"),
      ("画像や動画の中の物体や顔、文字などを分析するAWSサービスは。", "Amazon Rekognition")]),
]

QUIZ = [
    ("コールセンターの通話音声を、テキストに書き起こしたい。最も適したAWSサービスはどれか。",
     ["Amazon Transcribe", "Amazon Polly", "Amazon Translate", "Amazon Rekognition"], 0,
     "Transcribeは音声から文字への変換。Pollyは文字から音声、Translateは翻訳、Rekognitionは画像や動画の分析。"),
]
