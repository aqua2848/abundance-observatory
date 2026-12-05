# Abundance Radar 通知方式の比較

Phase 6ではdashboard内の通知だけを実装します。通知レベルは重大性、変化方向は指標値の向きを表し、両者は独立です。現行ルールはINFO/WATCHのみを生成します。

| 方式 | 費用 | 即時性 | 認証情報 | 通知過多対策 | 運用負担・安全性 | 見逃しリスク |
|---|---|---|---|---|---|---|
| ダッシュボード内 | 無料 | 次回閲覧時 | 不要 | フィルター、INFO/WATCH分離 | 低。GitHub Pagesの公開データだけを読む | 高。閲覧しないと気付かない |
| Actions実行結果 | 無料枠内 | 実行直後 | GitHub標準token | job summary、失敗ステップ | 低〜中。ログに機密値を出さない | 中。Actionsを見ない場合に見逃す |
| GitHub Issues | 無料 | email通知設定に依存 | workflow用権限 | digest上限、既存Issue照合 | 中。作成権限と重複制御が必要 | 低〜中。通知設定次第 |
| GitHub Discussions | 無料 | email/購読設定に依存 | workflow用権限 | digest単位で集約 | 中。公開投稿としての編集・管理が必要 | 中 |
| RSS / Atom | 無料 | readerの巡回間隔に依存 | 通常不要 | INFO/WATCH feed分割、重複ID | 低〜中。公開feedの鮮度とretraction表現が課題 | 中 |
| Email | 無料枠または有料 | 高 | SMTP/API secret | 抑制、日次digest、配信停止 | 高。宛先・secret・配信サービス管理が必要 | 低。ただし迷惑メール化の可能性 |
| 外部通知サービス | 無料枠・有料化の可能性 | 高 | token/secret | provider機能次第 | 高。登録、secret、障害・利用規約管理 | 低〜中 |

推奨順は dashboard + Actions summary です。外部通知は現時点で実装・送信せず、ユーザーと更新周期を確認してから別途設計します。Issue投稿は今回承認されていません。
