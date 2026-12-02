import React, { useState, useEffect, useRef, useCallback } from 'react';

const PANEL_WIDTH = 200;
const BACK_WIDTH = 56;
const ITEM_HEIGHT = 36;
const SLIDE_DURATION = 0.3;

export default function ContextMenu({ position, items, onAction, onClose }) {
  const [stack, setStack] = useState([{ items, title: null }]);
  const [activeIndex, setActiveIndex] = useState(-1);
  const [slideDir, setSlideDir] = useState(0);
  const [animating, setAnimating] = useState(false);
  const animTimeout = useRef(null);
  const menuRef = useRef(null);

  const currentLevel = stack[stack.length - 1];
  const canGoBack = stack.length > 1;
  const prevLevel = canGoBack ? stack[stack.length - 2] : null;

  useEffect(() => {
    const handler = (e) => {
      if (menuRef.current && !menuRef.current.contains(e.target)) {
        onClose();
      }
    };
    const timeout = setTimeout(() => {
      document.addEventListener('mousedown', handler);
    }, 0);
    return () => {
      clearTimeout(timeout);
      document.removeEventListener('mousedown', handler);
    };
  }, [onClose]);

  useEffect(() => {
    const handler = (e) => {
      if (e.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', handler);
    return () => document.removeEventListener('keydown', handler);
  }, [onClose]);

  useEffect(() => {
    const handler = (e) => {
      const visibleItems = currentLevel.items.filter((i) => !i.divider);
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        setActiveIndex((prev) => (prev < visibleItems.length - 1 ? prev + 1 : 0));
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        setActiveIndex((prev) => (prev > 0 ? prev - 1 : visibleItems.length - 1));
      } else if (e.key === 'ArrowRight') {
        e.preventDefault();
        const item = visibleItems[activeIndex];
        if (item && item.children) pushSubmenu(item);
      } else if (e.key === 'ArrowLeft') {
        e.preventDefault();
        if (canGoBack) goBack();
      } else if (e.key === 'Enter') {
        e.preventDefault();
        const item = visibleItems[activeIndex];
        if (item) handleClick(item);
      }
    };
    document.addEventListener('keydown', handler);
    return () => document.removeEventListener('keydown', handler);
  }, [currentLevel, activeIndex, canGoBack]);

  useEffect(() => {
    return () => clearTimeout(animTimeout.current);
  }, []);

  const pushSubmenu = useCallback((item) => {
    if (animating) return;
    setSlideDir(1);
    setAnimating(true);
    setStack((prev) => [...prev, { items: item.children, title: item.label }]);
    setActiveIndex(-1);
    animTimeout.current = setTimeout(() => {
      setAnimating(false);
      setSlideDir(0);
    }, SLIDE_DURATION * 1000);
  }, [animating]);

  const goBack = useCallback(() => {
    if (stack.length <= 1 || animating) return;
    setSlideDir(-1);
    setAnimating(true);
    setStack((prev) => prev.slice(0, -1));
    setActiveIndex(-1);
    animTimeout.current = setTimeout(() => {
      setAnimating(false);
      setSlideDir(0);
    }, SLIDE_DURATION * 1000);
  }, [stack.length, animating]);

  const handleClick = useCallback((item) => {
    if (item.children) {
      pushSubmenu(item);
    } else if (item.action) {
      onAction(item.action, position);
      onClose();
    }
  }, [onAction, onClose, position, pushSubmenu]);

  const visibleItems = currentLevel.items.filter((i) => !i.divider);

  const totalWidth = (canGoBack ? BACK_WIDTH : 0) + PANEL_WIDTH;
  const adjustedLeft = position.x + totalWidth > window.innerWidth
    ? Math.max(10, position.x - totalWidth)
    : position.x;

  const menuHeight = currentLevel.items.length * ITEM_HEIGHT + 16;
  const adjustedTop = position.y + menuHeight > window.innerHeight
    ? Math.max(10, window.innerHeight - menuHeight - 10)
    : position.y;

  const mainTransform = animating
    ? slideDir === 1 ? 'translateX(30px)' : 'translateX(-30px)'
    : 'translateX(0)';
  const mainOpacity = animating ? 0 : 1;

  const backTransform = animating && slideDir === 1
    ? 'translateX(-10px)'
    : 'translateX(0)';
  const backOpacity = animating && slideDir === 1 ? 0 : (canGoBack ? 1 : 0);

  return (
    <div
      ref={menuRef}
      style={{
        position: 'fixed',
        left: adjustedLeft,
        top: adjustedTop,
        zIndex: 9999,
        display: 'flex',
        direction: 'ltr',
        alignItems: 'stretch',
      }}
    >
      {/* Back Panel */}
      {canGoBack && (
        <div
          onClick={goBack}
          style={{
            width: BACK_WIDTH,
            background: '#16172a',
            border: '1px solid #313244',
            borderRight: 'none',
            borderRadius: '8px 0 0 8px',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            paddingTop: 12,
            cursor: 'pointer',
            transform: backTransform,
            opacity: backOpacity,
            transition: `transform ${SLIDE_DURATION}s ease, opacity ${SLIDE_DURATION}s ease`,
          }}
          onMouseEnter={(e) => { e.currentTarget.style.background = '#1e2040'; }}
          onMouseLeave={(e) => { e.currentTarget.style.background = '#16172a'; }}
        >
          <span style={{ fontSize: 16, color: '#89b4fa', marginBottom: 8 }}>
            ←
          </span>
          <span style={{
            fontSize: 9,
            color: '#89b4fa',
            writingMode: 'vertical-rl',
            textOrientation: 'mixed',
            transform: 'rotate(180deg)',
            letterSpacing: 1,
            fontWeight: 600,
            maxWidth: menuHeight - 40,
            overflow: 'hidden',
            textOverflow: 'ellipsis',
          }}>
            {prevLevel?.title || ''}
          </span>
        </div>
      )}

      {/* Main Panel */}
      <div
        style={{
          width: PANEL_WIDTH,
          background: '#1e1e2e',
          border: `1px solid ${canGoBack ? '#313244' : '#45475a'}`,
          borderRadius: '0 8px 8px 0',
          boxShadow: '0 8px 24px rgba(0,0,0,0.5)',
          overflow: 'hidden',
          transform: mainTransform,
          opacity: mainOpacity,
          transition: `transform ${SLIDE_DURATION}s ease, opacity ${SLIDE_DURATION}s ease`,
        }}
      >
        {currentLevel.items.map((item, i) => {
          if (item.divider) {
            return (
              <div
                key={`div-${i}`}
                style={{ height: 1, background: '#313244', margin: '4px 10px' }}
              />
            );
          }
          const visibleIdx = visibleItems.indexOf(item);
          const isActive = activeIndex === visibleIdx;

          return (
            <div
              key={i}
              onClick={() => handleClick(item)}
              onMouseEnter={() => setActiveIndex(visibleIdx)}
              onMouseLeave={() => setActiveIndex(-1)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 10,
                padding: '0 14px',
                height: ITEM_HEIGHT,
                cursor: 'pointer',
                background: isActive ? '#313244' : 'transparent',
                borderLeft: isActive ? '2px solid #89b4fa' : '2px solid transparent',
                transition: 'background 0.08s',
              }}
            >
              <span style={{ fontSize: 13, width: 22, textAlign: 'center', color: item.color || '#cdd6f4' }}>
                {item.icon}
              </span>
              <span style={{ fontSize: 13, color: isActive ? '#cdd6f4' : '#a6adc8', flex: 1 }}>
                {item.label}
              </span>
              {item.children && (
                <span style={{ fontSize: 10, color: isActive ? '#89b4fa' : '#6c7086' }}>
                  ▸
                </span>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}