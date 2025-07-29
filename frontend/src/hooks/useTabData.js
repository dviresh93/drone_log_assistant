import { useMemo } from 'react';
import { getContentKeysForTab } from '../config/appConfig';

/**
 * Custom hook for managing tab-related data
 */
export const useTabData = (
  activeMainTab,
  results,
  isFileUploaded
) => {
  // Get filtered buttons for the active tab
  const getFilteredButtonsForTab = useMemo(() => {
    if (!isFileUploaded || !results.length) {
      return [];
    }

    // Filter results that don't have timestamp data and exclude orchestration metadata
    const filteredResults = results.filter(item => 
      item.value !== null && 
      item.key !== "Timestamps" &&
      !item.key?.startsWith("_orchestration") &&
      !item.key?.startsWith("_metadata")
    );

    console.log('useTabData - filteredResults:', {
      count: filteredResults.length,
      nullKeys: filteredResults.filter(item => item.key === null || item.key === undefined).length,
      firstFewKeys: filteredResults.slice(0, 3).map(item => item.key)
    });

    if (activeMainTab === 'healthCheck') {
      // For health check tab, show all results except those that are for analyze tab  
      const analyzeKeys = getContentKeysForTab('analyze');
      return filteredResults.filter(item => !analyzeKeys.includes(item.key));
    } else if (activeMainTab === 'analyze') {
      // For analyze tab, only show results that match analyze content keys
      const analyzeKeys = getContentKeysForTab('analyze');
      return filteredResults.filter(item => analyzeKeys.includes(item.key));
    }
    
    return [];
  }, [activeMainTab, results, isFileUploaded]);

  // Get timestamps from results
  const timestamps = useMemo(() => {
    return results.find(result => result.key === "Timestamps")?.value || {};
  }, [results]);

  return {
    getFilteredButtonsForTab,
    timestamps
  };
};

export default useTabData; 