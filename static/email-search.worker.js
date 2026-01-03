/**
 * Email Search Web Worker
 * メールの検索処理をメインスレッドの外で実行
 * 大量メールの検索でもUI応答性を損なわない
 */

self.onmessage = (event) => {
  const { emails, query } = event.data;
  
  if (!query || !emails) {
    self.postMessage({ results: emails || [] });
    return;
  }

  const searchQuery = query.toLowerCase();
  
  // フィルタリング処理（重い計算）
  const results = emails.filter((email) => {
    const subject = (email.subject || '').toLowerCase();
    const fromName = (email.from_name || '').toLowerCase();
    const fromAddress = (email.from_address || '').toLowerCase();
    const bodyPreview = (email.body_preview || '').toLowerCase();
    
    // 複数フィールドでの検索
    return (
      subject.includes(searchQuery) ||
      fromName.includes(searchQuery) ||
      fromAddress.includes(searchQuery) ||
      bodyPreview.includes(searchQuery)
    );
  });

  self.postMessage({ results });
};
