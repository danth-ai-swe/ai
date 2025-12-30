import React, { useState } from 'react';
import axios from 'axios';
import { Box, TextField, Button, Container, Typography, LinearProgress, Chip } from '@mui/material';
import UploadFileIcon from '@mui/icons-material/UploadFile';

const StepFive: React.FC = () => {
    const [file, setFile] = useState<File | null>(null);
    const [text1, setText1] = useState<string>("<|im_start|> system\nBạn là một trợ lí AI hữu ích. Hãy trả lời người dùng một cách chính xác.<|im_end|>\n<|im_start|> user\n");
    const [text2, setText2] = useState<string>("<|im_end|>\n<|im_start|> assistant\n");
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

        const normalizedText1 = text1.replace(/\r\n/g, '\n').replace(/\r/g, '');
        const normalizedText2 = text2.replace(/\r\n/g, '\n').replace(/\r/g, '');

        formData.append('file', file);
        formData.append('text1', normalizedText1);
        formData.append('text2', normalizedText2);

        try {
            await axios.post('http://localhost:8000/format/', formData);
            setIsCompleted(true);
        } catch (error) {
            console.error("Error processing file:", error);
        } finally {
            setIsProcessing(false);
            setIsCompleted(true)
        }
    };

    return (
        <Container maxWidth="lg">
            <Box p={4}>
                <Typography variant="h4" gutterBottom>
                Bước 5: Tạo định dạng Prompt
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
                        
                        variant="outlined"
                        color="primary"
                        component="span"
                        startIcon={<UploadFileIcon />}
                        style={{ marginTop: '10px' }}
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

                <Box display="flex" alignItems="center" mt={2}>
                    <TextField
                        label="Text 1"
                        value={text1}
                        variant="outlined"
                        fullWidth
                        margin="normal"
                        multiline
                        maxRows={10} 
                        onChange={(e) => setText1(e.target.value)}
                        sx={{ mr: 2 }}
                    />
                    <Typography variant="h6" sx={{ whiteSpace: 'nowrap', mx: 2 }}>
                        <strong>+ Câu hỏi</strong>
                    </Typography>
                    <TextField
                        label="Text 2"
                        value={text2}
                        variant="outlined"
                        fullWidth
                        margin="normal"
                        multiline
                        maxRows={10} 
                        onChange={(e) => setText2(e.target.value)} 
                        sx={{ ml: 2 }}
                    />
                    <Typography variant="h6" sx={{ whiteSpace: 'nowrap', ml: 2 }}>
                        <strong>+ Trả lời</strong>
                    </Typography>
                </Box>

                <Box mt={2} display="flex" justifyContent="center" >
                    <Button
                       
                        onClick={handleSubmit}
                        disabled={isProcessing}
                        variant="contained"
                        color="primary"
                        sx={{ margin: 1 }}
                    >
                        {isProcessing ? "Đang xử lý..." : "Tạo định dạng"}
                    </Button>
                </Box>
                {isProcessing && <LinearProgress sx={{ mt: 2 }} />}
                {isCompleted && (
                    <Box mt={2} display="flex" justifyContent="center">
                        <a href="http://localhost:8000/download/?file_name=dataset.jsonl" download="dataset.jsonl">
                            <Button variant="contained" color="secondary" sx={{ margin: 1 }}>
                                Tải file JSONL
                            </Button>
                        </a>
                    </Box>
                )}
            </Box>
        </Container>
    );
};

export default StepFive;
