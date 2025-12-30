import React, { useState } from 'react';
import axios from 'axios';
import { Container, Typography, TextField, Button, Box, LinearProgress,Chip } from '@mui/material';
import UploadFileIcon from '@mui/icons-material/UploadFile';
const StepFour: React.FC = () => {
    const [file, setFile] = useState<File | null>(null);
    const [numBeams, setNumBeams] = useState(1);
    const [temperature, setTemperature] = useState(0.1);
    const [topP, setTopP] = useState(0.95);
    const [isProcessing, setIsProcessing] = useState(false);
    const [isCompleted, setIsCompleted] = useState(false);

    const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
        if (event.target.files) {
            setFile(event.target.files[0]);
            setIsCompleted(false); 
        }
    };

    const handleNumBeamsChange = (event: React.ChangeEvent<HTMLInputElement>) => {
        const value = parseInt(event.target.value);
        setNumBeams(Math.max(1, Math.min(10, value)));
    };

    const handleTemperatureChange = (event: React.ChangeEvent<HTMLInputElement>) => {
        const value = parseFloat(event.target.value);
        setTemperature(Math.max(0, Math.min(1, value)));
    };

    const handleTopPChange = (event: React.ChangeEvent<HTMLInputElement>) => {
        const value = parseFloat(event.target.value);
        setTopP(Math.max(0, Math.min(1, value)));
    };

    const handleSubmit = async () => {
        if (!file) return;

        setIsProcessing(true);
        setIsCompleted(false); 
        const formData = new FormData();
        formData.append('file', file);
        formData.append('num_beams', numBeams.toString());
        formData.append('temperature', temperature.toString());
        formData.append('top_p', topP.toString());

        try {
            await axios.post('http://localhost:8000/generate/', formData);
            setIsCompleted(true); 
        } catch (error) {
            console.error("Error generating questions:", error);
        } finally {
            setIsProcessing(false);
            setIsCompleted(true);
        }
    };

    return (
        <Container maxWidth="sm">
            <Box my={4}>
                <Typography variant="h4"  gutterBottom>
                    Bước 4: Tạo danh sách các câu hỏi và trả lời
                </Typography>
                <Box mt={2} display="flex" justifyContent="center">
                <input
                    accept=".xlsx"
                    style={{ display: 'none' }}
                    id="upload-file"
                    type="file"
                    onChange={handleFileChange}
                />
                <label htmlFor="upload-file">
                    <Button
                        fullWidth
                        variant="outlined"
                        color="primary"
                        component="span"
                        startIcon={<UploadFileIcon />}
                        style={{marginTop: '10px'}}
                    >
                        Chọn file Excel
                    </Button>
                </label>
                {file && (
                    
                        <Typography variant="subtitle1">
                            <Chip label={file.name} />
                        </Typography>
                    
                )}
                </Box>
                <TextField
                    label="Số câu hỏi"
                    type="number"
                    value={numBeams}
                    onChange={handleNumBeamsChange}
                    inputProps={{ min: 1, max: 10 }}
                    fullWidth
                    variant="outlined"
                    margin="normal"
                />

                <TextField
                    label="Temperature"
                    type="number"
                    value={temperature}
                    onChange={handleTemperatureChange}
                    inputProps={{ min: 0, max: 1, step: 0.01 }}  
                    fullWidth
                    variant="outlined"
                    margin="normal"
                />

                <TextField
                    label="Top P"
                    type="number"
                    value={topP}
                    onChange={handleTopPChange}
                    inputProps={{ min: 0, max: 1, step: 0.01 }}  
                    fullWidth
                    variant="outlined"
                    margin="normal"
                />

                <Box mt={2}>
                    <Button 
                        variant="contained" 
                        color="primary" 
                        fullWidth
                        onClick={handleSubmit} 
                        disabled={isProcessing}
                    >
                        {isProcessing ? "Đang chạy..." : "Tạo câu hỏi"}
                    </Button>
                </Box>

                {isProcessing && <LinearProgress sx={{ mt: 2 }} />}

                {isCompleted && (
                    <Box mt={2}>
                        <Button
                            variant="contained"
                            color="secondary"
                            fullWidth
                            href="http://localhost:8000/download/?file_name=step4Generates.xlsx"
                            download="step4Generates.xlsx"
                        >
                            Tải danh sách các câu hỏi và trả lời
                        </Button>
                    </Box>
                )}
            </Box>
        </Container>
    );
};

export default StepFour;
