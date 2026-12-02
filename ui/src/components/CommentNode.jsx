import React from 'react';

export default function CommentNode({ data, style }) {
  return (
    <div
      className="pcore-comment"
      style={{
        ...style,
        width: data.width,
        height: data.height,
        backgroundColor: `${data.color}22`,
        borderColor: `${data.color}88`,
      }}
    >
      <span className="pcore-comment-label" style={{ color: data.color }}>
        {data.label}
      </span>
    </div>
  );
}