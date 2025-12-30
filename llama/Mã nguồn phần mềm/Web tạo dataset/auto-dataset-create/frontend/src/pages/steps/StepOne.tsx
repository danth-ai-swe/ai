import React, {useState} from 'react';
import axios from 'axios';
import {Button, Container, Typography, Box, LinearProgress, Chip} from '@mui/material';
import UploadFileIcon from '@mui/icons-material/UploadFile';

const StepOne: React.FC = () => {
    const [file, setFile] = useState<File | null>(null);
    const [isProcessing, setIsProcessing] = useState(false);
    const [isCompleted, setIsCompleted] = useState(false);

    const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
        if (event.target.files) {
            setFile(event.target.files[0]);
            setIsCompleted(false);
        }
    };

    const handleSubmit = async () => {
        if (!file) return;

        setIsProcessing(true);
        setIsCompleted(false);
        const formData = new FormData();
        formData.append('file', file);

        try {
            await axios.post('http://localhost:8000/scan/', formData);
            setIsCompleted(true);
        } catch (error) {
            console.error("Error processing file:", error);
        } finally {
            setIsProcessing(false);
            setIsCompleted(true);
        }
    };

    return (
        <Container maxWidth="sm">
            <Box p={4}>
                <Typography variant="h4" gutterBottom>
                Bước 1: Chuyển đổi tài liệu PDF thành tài liệu TXT
                </Typography>
                <Box mt={2} display="flex" justifyContent="center">
                <input
                    accept=".pdf"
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
                        Chọn file PDF
                    </Button>
                </label>
                {file && (
                    
                        <Typography variant="subtitle1">
                            <Chip label={file.name} />
                        </Typography>
                   
                )}
                </Box>
                <Box mt={2}>
                    <Button
                        fullWidth
                        onClick={handleSubmit}
                        disabled={isProcessing}
                        variant="contained"
                        color="primary"
                        style={{marginTop: '10px'}}
                    >
                        {isProcessing ? "Đang xử lý..." : "Chuyển đổi PDF"}
                    </Button>
                </Box>
                {isProcessing && <LinearProgress sx={{mt: 2}}/>}
                {isCompleted && (
                    <Box mt={2}>
                        <a href={`http://localhost:8000/download/?file_name=step1Scans.txt`}>
                            <Button fullWidth variant="contained" color="secondary" style={{marginTop: '10px'}}>
                                Tải file
                            </Button>
                        </a>
                    </Box>
                )}
            </Box>
        </Container>
    );
};

export default StepOne;
