import React, { useState, useEffect, useCallback } from 'react';
import ReactDOM from 'react-dom/client';
import axios from 'axios';
import {
  Container, Row, Col, Button, Form, ListGroup, Badge, Spinner,
  Alert, InputGroup, Nav, Navbar
} from 'react-bootstrap';
import 'bootstrap/dist/css/bootstrap.min.css';
import './webmail.css';

// CSRF トークン取得
function getCSRFToken() {
  let token = document.querySelector('meta[name="csrf-token"]')?.content;
  if (!token) {
    token = document.querySelector('[name=csrfmiddlewaretoken]')?.value;
  }
  if (token) {
    axios.defaults.headers.common['X-CSRFToken'] = token;
  }
  return token;
}

getCSRFToken();

// フォルダーアイコン
const getFolderIcon = (name) => {
  const lowerName = name.toLowerCase();
  if (lowerName.includes('inbox')) return '📥';
  if (lowerName.includes('sent') || lowerName.includes('送信')) return '📤';
  if (lowerName.includes('draft') || lowerName.includes('下書き')) return '📝';
  if (lowerName.includes('trash') || lowerName.includes('ゴミ箱') || lowerName.includes('bin')) return '🗑️';
  if (lowerName.includes('spam') || lowerName.includes('junk') || lowerName.includes('迷惑')) return '⚠️';
  if (lowerName.includes('archive') || lowerName.includes('すべて')) return '📦';
  return '📁';
};

// フォルダーツリーアイテム
function FolderTreeItem({ folder, selectedFolder, onSelect, depth = 0 }) {
  const [expanded, setExpanded] = useState(depth === 0);
  const hasChildren = folder.children && folder.children.length > 0;
  const isSelected = selectedFolder === folder.name;

  return (
    <>
      <ListGroup.Item
        action
        active={isSelected}
        onClick={() => onSelect(folder.name)}
        className="d-flex align-items-center py-2 px-2"
        style={{ paddingLeft: `${depth * 16 + 8}px`, cursor: 'pointer' }}
      >
        {hasChildren && (
          <span
            onClick={(e) => { e.stopPropagation(); setExpanded(!expanded); }}
            style={{ cursor: 'pointer', marginRight: '4px', fontSize: '10px' }}
          >
            {expanded ? '▼' : '▶'}
          </span>
        )}
        {!hasChildren && <span style={{ width: '14px', display: 'inline-block' }} />}
        <span className="me-2">{getFolderIcon(folder.name)}</span>
        <span className="flex-grow-1 text-truncate small">{folder.display_name || folder.name}</span>
        {folder.unread_count > 0 && (
          <Badge bg="primary" pill className="ms-auto">{folder.unread_count}</Badge>
        )}
      </ListGroup.Item>
      {hasChildren && expanded && folder.children.map(child => (
        <FolderTreeItem
          key={child.name}
          folder={child}
          selectedFolder={selectedFolder}
          onSelect={onSelect}
          depth={depth + 1}
        />
      ))}
    </>
  );
}

// メールリストアイテム
function EmailListItem({ email, isSelected, onSelect, isCheckboxSelected, onToggleCheckbox }) {
  const date = new Date(email.received_at);
  const today = new Date();
  const isToday = date.toDateString() === today.toDateString();
  const dateStr = isToday
    ? date.toLocaleTimeString('ja-JP', { hour: '2-digit', minute: '2-digit' })
    : date.toLocaleDateString('ja-JP', { month: 'short', day: 'numeric' });

  return (
    <ListGroup.Item
      action
      active={isSelected}
      className={`py-2 px-3 ${!email.is_read ? 'fw-bold' : ''} d-flex align-items-start gap-2`}
      style={{ cursor: 'pointer', borderLeft: isSelected ? '3px solid #0d6efd' : 'none' }}
    >
      <input
        type="checkbox"
        checked={isCheckboxSelected}
        onChange={() => onToggleCheckbox(email.uid)}
        onClick={(e) => e.stopPropagation()}
        style={{ marginTop: '4px', cursor: 'pointer' }}
      />
      <div className="flex-grow-1 min-width-0" onClick={() => onSelect(email)} style={{ cursor: 'pointer' }}>
        <div className="d-flex justify-content-between align-items-start mb-1">
          <div className="text-truncate flex-grow-1 me-2">
            {email.from_name || email.from_address}
          </div>
        <small className="text-muted text-nowrap">{dateStr}</small>
        </div>
        <div className="text-truncate small mb-1">{email.subject || '(件名なし)'}</div>
        <div className="text-truncate small text-muted">
          {email.body_preview || email.body?.substring(0, 100) || ''}
        </div>
        <div className="d-flex gap-1 mt-1">
          {email.has_attachments && <span className="text-muted small">📎</span>}
          {email.is_flagged && <span>⭐</span>}
        </div>
      </div>
    </ListGroup.Item>
  );
}

// メール詳細ペイン
function EmailDetailPane({ email, loading }) {
  if (loading) {
    return (
      <div className="d-flex justify-content-center align-items-center" style={{ flex: 1, height: '100%' }}>
        <Spinner animation="border" variant="primary" />
      </div>
    );
  }

  if (!email) {
    return (
      <div className="d-flex justify-content-center align-items-center" style={{ flex: 1, height: '100%', color: '#6c757d' }}>
        メールを選択してください
      </div>
    );
  }

  const date = new Date(email.received_at);
  const dateStr = date.toLocaleString('ja-JP');

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', overflow: 'hidden' }}>
      <div className="email-detail-scroll" style={{ overflowY: 'scroll', flex: 1, minHeight: 0 }}>
        <div className="p-3">
          <div className="mb-3 pb-3 border-bottom">
            <h5 className="mb-3">{email.subject || '(件名なし)'}</h5>
            <div className="small text-muted mb-2">
              <strong>差出人:</strong> {email.from_name || email.from_address}
            </div>
            {email.to_addresses && (
              <div className="small text-muted mb-2">
                <strong>宛先:</strong> {email.to_addresses}
              </div>
            )}
            <div className="small text-muted">
              <strong>日時:</strong> {dateStr}
            </div>
          </div>
          
          <div className="mb-3">
            {email.html_body ? (
              <div dangerouslySetInnerHTML={{ __html: email.html_body }} />
            ) : (
              <div style={{ whiteSpace: 'pre-wrap' }}>{email.body || '(本文なし)'}</div>
            )}
          </div>

          {email.attachments && email.attachments.length > 0 && (
            <div className="mt-3 pt-3 border-top">
              <strong className="small text-muted">添付ファイル ({email.attachments.length})</strong>
              <ListGroup className="mt-2">
                {email.attachments.map((att, idx) => (
                  <ListGroup.Item key={idx} className="d-flex justify-content-between align-items-center py-2">
                    <span className="small">📎 {att.filename}</span>
                    <span className="small text-muted">{att.size}</span>
                  </ListGroup.Item>
                ))}
              </ListGroup>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// メインアプリケーション
function WebMailApp() {
  const [folders, setFolders] = useState([]);
  const [accountEmail, setAccountEmail] = useState('');
  const [selectedFolder, setSelectedFolder] = useState('INBOX');
  const [emails, setEmails] = useState([]);
  const [selectedEmail, setSelectedEmail] = useState(null);
  const [loading, setLoading] = useState(false);
  const [loadingFolders, setLoadingFolders] = useState(true);
  const [loadingEmail, setLoadingEmail] = useState(false);
  const [error, setError] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedEmails, setSelectedEmails] = useState(new Set());
  const [emailListWidth, setEmailListWidth] = useState(33); // デフォルト33%
  const [isResizing, setIsResizing] = useState(false);

  // フォルダーツリー構築
  const buildFolderTree = (folders) => {
    const tree = [];
    const map = {};

    folders.forEach(folder => {
      map[folder.name] = { ...folder, children: [] };
    });

    folders.forEach(folder => {
      const node = map[folder.name];
      const parts = folder.name.split('/');
      if (parts.length === 1) {
        tree.push(node);
      } else {
        const parentName = parts.slice(0, -1).join('/');
        if (map[parentName]) {
          map[parentName].children.push(node);
        } else {
          tree.push(node);
        }
      }
    });

    return tree;
  };

  // フォルダー読み込み
  const loadFolders = useCallback(async () => {
    setLoadingFolders(true);
    setError(null);
    try {
      const res = await axios.get('/admin/api/mailboxes');
      if (res.data.success) {
        setFolders(res.data.mailboxes || []);
        setAccountEmail(res.data.email || '');
      } else {
        throw new Error(res.data.error || 'フォルダー取得に失敗しました');
      }
    } catch (err) {
      console.error('フォルダー読み込みエラー:', err);
      setError('フォルダーの読み込みに失敗しました');
    } finally {
      setLoadingFolders(false);
    }
  }, []);

  // メール一覧読み込み
  const loadEmails = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await axios.get('/admin/api/outlook-emails', {
        params: { folder: selectedFolder, limit: 100 }
      });
      if (res.data.success) {
        setEmails(res.data.emails || []);
      } else {
        throw new Error(res.data.error || 'メール取得に失敗しました');
      }
    } catch (err) {
      console.error('メール読み込みエラー:', err);
      setError('メールの読み込みに失敗しました');
    } finally {
      setLoading(false);
    }
  }, [selectedFolder]);

  // メール詳細読み込み
  const loadEmailDetail = useCallback(async (email) => {
    setSelectedEmail(email);
    setLoadingEmail(true);
    try {
      const res = await axios.get(`/admin/api/outlook-emails/${email.uid}`, {
        params: { folder: selectedFolder }
      });
      if (res.data.success && res.data.email) {
        setSelectedEmail(prev => ({ ...prev, ...res.data.email }));
      }
    } catch (err) {
      console.error('メール詳細読み込みエラー:', err);
    } finally {
      setLoadingEmail(false);
    }
  }, [selectedFolder]);

  // すべて選択
  const selectAllEmails = () => {
    const allUids = new Set(filteredEmails.map(email => email.uid));
    setSelectedEmails(allUids);
  };

  // 選択解除
  const clearSelection = () => {
    setSelectedEmails(new Set());
  };

  // 個別選択
  const toggleEmailSelection = (uid) => {
    const newSelected = new Set(selectedEmails);
    if (newSelected.has(uid)) {
      newSelected.delete(uid);
    } else {
      newSelected.add(uid);
    }
    setSelectedEmails(newSelected);
  };

  // 削除
  const deleteSelectedEmails = async () => {
    if (selectedEmails.size === 0) {
      alert('削除するメールを選択してください');
      return;
    }
    
    if (!confirm(`${selectedEmails.size}件のメールを削除しますか？`)) {
      return;
    }

    try {
      for (const uid of selectedEmails) {
        await axios.delete(`/admin/api/outlook-emails/${uid}`, {
          params: { folder: selectedFolder }
        }).catch(err => console.log('削除エラー:', err));
      }
      setSelectedEmails(new Set());
      loadEmails();
      alert('削除しました');
    } catch (err) {
      console.error('削除エラー:', err);
      alert('削除に失敗しました');
    }
  };

  // リサイザー開始
  const handleResizerMouseDown = () => {
    setIsResizing(true);
  };

  // マウスムーブでリサイズ
  useEffect(() => {
    if (!isResizing) return;

    const handleMouseMove = (e) => {
      const container = document.querySelector('.webmail-container');
      if (!container) return;

      const containerRect = container.getBoundingClientRect();
      const relativeX = e.clientX - containerRect.left;
      const containerWidth = containerRect.width;
      
      // sidebar幅の約170px + 新幅を計算
      const sidebarWidth = 170;
      const newEmailListWidth = ((relativeX - sidebarWidth) / (containerWidth - sidebarWidth)) * 100;
      
      // 20%から60%の範囲に制限
      if (newEmailListWidth >= 20 && newEmailListWidth <= 60) {
        setEmailListWidth(newEmailListWidth);
      }
    };

    const handleMouseUp = () => {
      setIsResizing(false);
    };

    document.addEventListener('mousemove', handleMouseMove);
    document.addEventListener('mouseup', handleMouseUp);

    return () => {
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
    };
  }, [isResizing]);

  // 初期化
  useEffect(() => {
    loadFolders();
  }, [loadFolders]);

  // フォルダー変更時にメール読み込み
  useEffect(() => {
    if (selectedFolder) {
      loadEmails();
      setSelectedEmail(null);
      setSelectedEmails(new Set());
    }
  }, [selectedFolder, loadEmails]);

  // 検索フィルタリング
  const filteredEmails = emails.filter(email => {
    if (!searchQuery) return true;
    const q = searchQuery.toLowerCase();
    return (
      email.subject?.toLowerCase().includes(q) ||
      email.from_name?.toLowerCase().includes(q) ||
      email.from_address?.toLowerCase().includes(q) ||
      email.body?.toLowerCase().includes(q)
    );
  });

  const folderTree = buildFolderTree(folders);

  return (
    <Container fluid className="webmail-container p-0 d-flex flex-column" style={{ height: '100%' }}>
      {/* ツールバー */}
      <Navbar bg="light" className="border-bottom px-3 py-2 flex-shrink-0">
        <Button variant="outline-secondary" size="sm" className="me-2" onClick={loadEmails}>
          🔄 更新
        </Button>
        <Button variant="primary" size="sm" className="me-2">
          ✉️ 新規作成
        </Button>
        <Button 
          variant="outline-primary" 
          size="sm" 
          className="me-2"
          onClick={selectedEmails.size === emails.length ? clearSelection : selectAllEmails}
        >
          {selectedEmails.size === 0 ? '☐ すべて選択' : '☑ 選択解除'}
        </Button>
        <Button 
          variant="outline-danger" 
          size="sm" 
          className="me-2"
          disabled={selectedEmails.size === 0}
          onClick={deleteSelectedEmails}
        >
          🗑️ 削除 ({selectedEmails.size})
        </Button>
        <Form.Control
          type="search"
          placeholder="検索..."
          size="sm"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          style={{ maxWidth: '300px' }}
        />
      </Navbar>

      {error && <Alert variant="danger" className="m-2 flex-shrink-0">{error}</Alert>}

      {/* メインコンテンツ */}
      <div className="d-flex flex-grow-1" style={{ minHeight: 0, overflow: 'hidden' }}>
        {/* サイドバー */}
        <div className="bg-light sidebar-divider" style={{ width: '170px', overflow: 'hidden', minHeight: 0, height: '100%', flexShrink: 0 }}>
          <div className="sidebar-scroll" style={{ overflowY: 'auto', flex: 1, minHeight: 0, scrollbarWidth: 'none', msOverflowStyle: 'none', height: '100%' }}>
            {accountEmail && (
              <div className="p-2 fw-bold border-bottom text-muted small text-truncate">
                {accountEmail}
              </div>
            )}
            {loadingFolders ? (
              <div className="text-center p-3">
                <Spinner animation="border" size="sm" />
                <div className="small mt-2">読み込み中...</div>
              </div>
            ) : folders.length === 0 ? (
              <div className="text-center p-3 text-muted small">
                フォルダーがありません
              </div>
            ) : (
              <ListGroup variant="flush">
                {folderTree.map(folder => (
                  <FolderTreeItem
                    key={folder.name}
                    folder={folder}
                    selectedFolder={selectedFolder}
                    onSelect={setSelectedFolder}
                  />
                ))}
              </ListGroup>
            )}
          </div>
        </div>

        {/* メール一覧 */}
        <div className="d-flex flex-column" style={{ width: `${emailListWidth}%`, overflow: 'hidden', minHeight: 0, height: '100%', minWidth: '200px' }}>
          {loading ? (
            <div className="text-center p-3 d-flex align-items-center justify-content-center" style={{ flex: 1 }}>
              <Spinner animation="border" />
            </div>
          ) : filteredEmails.length === 0 ? (
            <div className="text-center p-3 text-muted d-flex align-items-center justify-content-center" style={{ flex: 1 }}>
              メールがありません
            </div>
          ) : (
            <div className="email-list-scroll" style={{ overflowY: 'scroll', flex: 1, minHeight: 0 }}>
              <ListGroup variant="flush">
                {filteredEmails.map(email => (
                  <EmailListItem
                    key={email.uid}
                    email={email}
                    isSelected={selectedEmail?.uid === email.uid}
                    onSelect={loadEmailDetail}
                    isCheckboxSelected={selectedEmails.has(email.uid)}
                    onToggleCheckbox={toggleEmailSelection}
                  />
                ))}
              </ListGroup>
            </div>
          )}
        </div>

        {/* リサイザー */}
        <div
          onMouseDown={handleResizerMouseDown}
          style={{
            width: '6px',
            backgroundColor: isResizing ? '#0d6efd' : '#ddd',
            cursor: 'col-resize',
            flexShrink: 0,
            transition: isResizing ? 'none' : 'background-color 0.2s',
          }}
        />

        {/* メール詳細 */}
        <div className="d-flex flex-column" style={{ flex: 1, overflow: 'hidden', minHeight: 0, height: '100%' }}>
          <EmailDetailPane email={selectedEmail} loading={loadingEmail} />
        </div>
      </div>
    </Container>
  );
}

// マウント
const container = document.getElementById('webmail-app');
if (container) {
  const root = ReactDOM.createRoot(container);
  root.render(<WebMailApp />);
}
