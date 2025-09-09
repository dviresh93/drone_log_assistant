import React, { useState } from 'react';
import axios from 'axios';

const Visualize3DButton = () => {
    const [isLoading, setIsLoading] = useState(false);

    const handleVisualize = async () => {
        setIsLoading(true);
        try {
            console.log('Requesting visualization...');
            const response = await axios.post('/visualize_3d');
            console.log('Visualization response:', response.data);
            
            if (response.data.status === 'success') {
                const viewerUrl = `https://app.rerun.io/version/0.21.0?recording=${
                    encodeURIComponent(window.location.origin + '/get_recording/' + response.data.recording_path)
                }`;
                console.log('Opening viewer URL:', viewerUrl);
                window.open(viewerUrl, '_blank');
            } else {
                console.error('Visualization failed:', response.data.message);
                alert('Failed to generate visualization: ' + response.data.message);
            }
        } catch (error) {
            console.error('Error generating visualization:', error);
            alert('Error generating visualization. Check console for details.');
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <button 
            onClick={handleVisualize}
            className="visualize-3d-button"
            disabled={isLoading}
        >
            {isLoading ? 'Generating...' : '3D Plot'}
        </button>
    );
};

export default Visualize3DButton; 