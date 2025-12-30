import React, { useState } from 'react';
import { Grid, Box, Typography } from '@mui/material';
import Sidebar from '../components/Sidebar';
import StepOne from './steps/StepOne';
import StepTwo from './steps/StepTwo';
import StepThree from './steps/StepThree';
import StepFour from './steps/StepFour';
import StepFive from './steps/StepFive';
import diagram from "../img/diagram.png"

const Home: React.FC = () => {
    const [currentStep, setCurrentStep] = useState<number>(0);

    const renderStepContent = () => {
        switch (currentStep) {
            case 1:
                return <StepOne />;
            case 2:
                return <StepTwo />;
            case 3:
                return <StepThree />;
            case 4:
                return <StepFour />;
            case 5:
                return <StepFive />;
            default:
                return (
                    <Box p={4} >
                        <Typography variant="h4">Chào mừng bạn đến với trang chủ! Vui lòng chọn các bước từ thanh bên trái.</Typography>
                        <Box mt={5} display="flex" justifyContent="center">
                        <img src={diagram} alt="diagram"/>
                        </Box>
                    </Box>
                );
        }
    };

    return (
        <Grid container>
            {/* Sidebar */}
            <Grid item xs={2}>
                <Sidebar onSelectStep={setCurrentStep} />
            </Grid>

            {/* Main Content */}
            <Grid item xs={10}>
                {renderStepContent()}
            </Grid>
        </Grid>
    );
};

export default Home;
