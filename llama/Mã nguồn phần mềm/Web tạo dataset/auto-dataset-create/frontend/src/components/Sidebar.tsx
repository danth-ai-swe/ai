import React from 'react';
import { Drawer, Box, List, ListItem, ListItemIcon, ListItemText } from '@mui/material';
import { Home as HomeIcon } from '@mui/icons-material';
import DatasetIcon from '@mui/icons-material/Dataset';
import logo from '../img/logo-nlu-ai.png';

interface SidebarProps {
    onSelectStep: (step: number) => void;
}

const Sidebar: React.FC<SidebarProps> = ({ onSelectStep }) => {
    return (
        <Drawer
            variant="permanent"
            anchor="left"
            PaperProps={{
                sx: { width: 200, backgroundColor: "#f5f5f5" }
            }}
        >
            <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', py: 2 }}>
                <img src={logo} alt="Logo" style={{ width: 150, marginBottom: 20 }} />
                <List>
                    <ListItem button onClick={() => onSelectStep(0)}>
                        <ListItemIcon>
                            <HomeIcon />
                        </ListItemIcon>
                        <ListItemText primary="Home" />
                    </ListItem>
                    {["Bước 1", "Bước 2", "Bước 3", "Bước 4", "Bước 5"].map((text, index) => (
                        <ListItem 
                            button 
                            key={text} 
                            onClick={() => onSelectStep(index + 1)}
                        >
                            <ListItemIcon>
                                <DatasetIcon/>
                            </ListItemIcon>
                            <ListItemText primary={text} />
                        </ListItem>
                    ))}
                </List>
            </Box>
        </Drawer>
    );
};

export default Sidebar;
