# Infinite Loop Analysis - AISummary Component

## Current Problem Flow (Infinite Loop)

```mermaid
sequenceDiagram
    participant User
    participant App
    participant AISummary
    participant Browser

    User->>App: Upload file
    App->>App: setProcessingState('completed')
    App->>AISummary: Pass props: {processingState: 'completed', results: [...]}
    
    Note over AISummary: useEffect triggers due to processingState change
    AISummary->>AISummary: useEffect runs (line 289-326)
    AISummary->>AISummary: Check cache - No cache found
    AISummary->>AISummary: setIsWaitingForAI(true)
    AISummary->>App: onAISummaryStateChange('idle')
    
    Note over App: State update triggers re-render
    App->>App: setAiSummaryState('idle')
    App->>App: setLoading(false)
    App->>Browser: Re-render triggered
    
    Note over Browser: React re-renders with "new" props
    Browser->>AISummary: Re-render with same props
    
    Note over AISummary: useEffect triggers AGAIN (React sees this as new render)
    AISummary->>AISummary: useEffect runs AGAIN
    AISummary->>AISummary: Same conditions met
    AISummary->>App: onAISummaryStateChange('idle') AGAIN
    
    Note over App,AISummary: INFINITE LOOP STARTS
    loop Every render cycle
        App->>App: setAiSummaryState('idle')
        App->>Browser: Re-render
        Browser->>AISummary: Re-render
        AISummary->>AISummary: useEffect runs
        AISummary->>App: onAISummaryStateChange('idle')
    end
```

## Why This Happens

```mermaid
flowchart TD
    A[AISummary useEffect runs] --> B{Check conditions}
    B -->|processingState completed| C[Call onAISummaryStateChange idle]
    C --> D[App.js handleAISummaryStateChange runs]
    D --> E[setAiSummaryState idle]
    E --> F[App.js re-renders]
    F --> G[AISummary receives new props]
    G --> H[React schedules useEffect to run again]
    H --> A
    
    style A fill:#ff6b6b
    style C fill:#ff6b6b
    style E fill:#ff6b6b
    style H fill:#ff6b6b
```

## What We Tried (And Why They Failed)

```mermaid
flowchart LR
    subgraph "Attempt 1: Disable checkAISummaryStatus"
        A1[Disable function] --> B1[❌ useEffect still runs]
    end
    
    subgraph "Attempt 2: Add state guards"
        A2[Add isStreamingActive check] --> B2[❌ Guards prevent requests, not useEffect]
    end
    
    subgraph "Attempt 3: Change callback values"
        A3[Change 'generating' to 'idle'] --> B3[❌ Callback still triggers re-render]
    end
    
    subgraph "Attempt 4: Modify loader logic"
        A4[Update shouldShowLoader] --> B4[❌ useEffect loop unchanged]
    end
    
    style B1 fill:#ff6b6b
    style B2 fill:#ff6b6b  
    style B3 fill:#ff6b6b
    style B4 fill:#ff6b6b
```

## Proposed Solution: useRef Flag

```mermaid
sequenceDiagram
    participant User
    participant App
    participant AISummary
    participant hasNotifiedParent

    User->>App: Upload file
    App->>App: setProcessingState('completed')
    App->>AISummary: Pass props: {processingState: 'completed', results: [...]}
    
    Note over AISummary: Reset flag when new results arrive
    AISummary->>hasNotifiedParent: Set to false (useEffect on results change)
    
    Note over AISummary: Main useEffect triggers
    AISummary->>AISummary: useEffect runs (line 289-326)
    AISummary->>hasNotifiedParent: Check flag value
    hasNotifiedParent-->>AISummary: false (not notified yet)
    
    AISummary->>AISummary: setIsWaitingForAI(true)
    AISummary->>App: onAISummaryStateChange('idle') ONCE ONLY
    AISummary->>hasNotifiedParent: Set to true
    
    App->>App: setAiSummaryState('idle')
    App->>AISummary: Re-render with updated state
    
    Note over AISummary: useEffect runs again on re-render
    AISummary->>hasNotifiedParent: Check flag value  
    hasNotifiedParent-->>AISummary: true (already notified)
    AISummary->>AISummary: Skip callback NO LOOP
    
    Note over AISummary: Component stabilizes
```

## Solution Implementation

```mermaid
flowchart TD
    A[File Upload] --> B[New results arrive]
    B --> C[Reset hasNotifiedParent = false]
    C --> D[useEffect runs processingState completed]
    D --> E{hasNotifiedParent.current?}
    E -->|false| F[Call onAISummaryStateChange idle]
    F --> G[Set hasNotifiedParent = true]
    G --> H[App re-renders AISummary]
    H --> I[useEffect runs again]
    I --> J{hasNotifiedParent.current?}
    J -->|true| K[Skip callback Loop broken]
    E -->|true| K
    
    style C fill:#4ecdc4
    style G fill:#4ecdc4
    style K fill:#45b7d1
```

## Code Changes Required

```javascript
// Add ref to track notification state
const hasNotifiedParent = useRef(false);

// Reset flag when new results arrive
useEffect(() => {
  hasNotifiedParent.current = false;
}, [results]);

// Modified main useEffect
useEffect(() => {
  if (results && results.length > 0 && processingState === 'completed') {
    // Only notify parent once per processing cycle
    if (!hasNotifiedParent.current) {
      if (summaryCache.data && summaryCache.reportType === reportType) {
        onAISummaryStateChange('completed');
      } else {
        onAISummaryStateChange('idle');
      }
      hasNotifiedParent.current = true;
    }
    setIsWaitingForAI(true);
  }
}, [results, processingState]);
```