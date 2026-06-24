'use client';

import ReactDiffViewer from 'react-diff-viewer-continued';

interface Props {
  oldCode: string;
  newCode: string;
}

export default function CodeDiffViewer({ oldCode, newCode }: Props) {
  // We apply custom styles to match the dark theme and glassmorphism
  const newStyles = {
    variables: {
      dark: {
        diffViewerBackground: 'transparent',
        addedBackground: 'rgba(34, 197, 94, 0.1)',
        addedColor: '#4ade80',
        removedBackground: 'rgba(239, 68, 68, 0.1)',
        removedColor: '#f87171',
        wordAddedBackground: 'rgba(34, 197, 94, 0.3)',
        wordRemovedBackground: 'rgba(239, 68, 68, 0.3)',
        emptyLineBackground: 'transparent',
        gutterBackground: 'rgba(255, 255, 255, 0.02)',
        gutterBackgroundDark: 'rgba(255, 255, 255, 0.05)',
        highlightBackground: 'rgba(255, 255, 255, 0.05)',
        highlightGutterBackground: 'rgba(255, 255, 255, 0.05)',
        codeFoldGutterBackground: 'transparent',
        codeFoldBackground: 'transparent',
        titleColor: '#e2e8f0',
        lineNumberColor: '#64748b',
        codeFontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace',
      }
    },
    line: {
      padding: '4px 8px',
      fontSize: '12px',
    }
  };

  return (
    <div className="glass-card overflow-hidden text-left border border-border">
      <ReactDiffViewer
        oldValue={oldCode}
        newValue={newCode}
        splitView={true}
        useDarkTheme={true}
        styles={newStyles}
        hideLineNumbers={false}
        showDiffOnly={false}
      />
    </div>
  );
}
