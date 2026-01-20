// static/script.js - Updated to work with the provided HTML structure

document.addEventListener('DOMContentLoaded', function() {
    console.log('Crop Recommendation System initialized');
    
    const form = document.getElementById('cropForm');
    const resultDiv = document.getElementById('result');
    const resetBtn = document.getElementById('resetBtn');
    const recommendationDetails = document.getElementById('recommendationDetails');
    const cropExplanation = document.getElementById('cropExplanation');
    const plantingSeason = document.getElementById('plantingSeason');
    
    // ===============================
    // INPUT VALIDATION STYLING
    // ===============================
    
    const inputs = document.querySelectorAll('input[type="number"]');
    inputs.forEach(input => {
        input.addEventListener('blur', function() {
            if (this.checkValidity()) {
                this.classList.remove('invalid');
                this.classList.add('valid');
            } else {
                this.classList.remove('valid');
                this.classList.add('invalid');
            }
        });
    });
    
    // ===============================
    // FORM SUBMISSION HANDLER
    // ===============================
    
    form.addEventListener('submit', async function(e) {
        e.preventDefault();
        console.log('Form submitted');
        
        // Show loading state
        resultDiv.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Analyzing...';
        recommendationDetails.classList.add('hidden');
        
        try {
            // Validate form
            if (!form.checkValidity()) {
                throw new Error('Please fill in all required fields with valid values');
            }
            
            // Collect form data
            const formData = {
                Land_Surface_Temp_C: parseFloat(document.getElementById('Land_Surface_Temp_C').value),
                NDVI: parseFloat(document.getElementById('NDVI').value),
                Soil_Moisture_$: parseFloat(document.getElementById('Soil_Moisture_%').value),
                Rainfall_mm: parseFloat(document.getElementById('Rainfall_mm').value),
                Evapotranspiration_mm: parseFloat(document.getElementById('Evapotranspiration_mm').value),
                Min_Temp_C: parseFloat(document.getElementById('Min_Temp_C').value),
                Max_Temp_C: parseFloat(document.getElementById('Max_Temp_C').value),
                Wind_Speed_kmph: parseFloat(document.getElementById('Wind_Speed_kmph').value),
                Humidity_$: parseFloat(document.getElementById('Humidity_%').value),
                Temperature_C: parseFloat(document.getElementById('Temperature_C').value),
                Soil_pH: parseFloat(document.getElementById('Soil_pH').value),
                Sunshine_Hours: parseFloat(document.getElementById('Sunshine_Hours').value)
            };
            
            console.log('Sending data to /predict:', formData);
            
            // Send to Flask backend
            const response = await fetch('/predict', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(formData)
            });
            
            console.log('Response status:', response.status);
            
            if (!response.ok) {
                const errorText = await response.text();
                console.error('Server error details:', errorText);
                throw new Error(`Server error (${response.status})`);
            }
            
            const result = await response.json();
            console.log('Received result from server:', result);
            
            // Display the result
            displayResult(result);
            
        } catch (error) {
            console.error('API Error:', error);
            showError(`API Error: ${error.message}. Using simulation...`);
            
            // Use simulation as fallback after a short delay
            setTimeout(() => {
                useLocalSimulation();
            }, 1000);
        }
    });
    
    // ===============================
    // RESET FUNCTION
    // ===============================
    
    resetBtn.addEventListener('click', function() {
        form.reset();
        resultDiv.textContent = "Enter data to get recommendation";
        resultDiv.style.color = "#1b5e20"; // Reset to original color
        recommendationDetails.classList.add('hidden');
        
        // Remove validation styling
        inputs.forEach(input => {
            input.classList.remove('valid');
            input.classList.remove('invalid');
        });
    });
    
    // ===============================
    // DISPLAY FUNCTIONS
    // ===============================
    
    function displayResult(result) {
        // Extract crop name from result
        let crop = '';
        if (result.crop) {
            crop = result.crop;
        } else if (result.recommended_crop) {
            crop = result.recommended_crop;
        } else if (result.prediction) {
            crop = result.prediction;
        } else {
            crop = 'No recommendation available';
        }
        
        // Display crop with animation
        resultDiv.innerHTML = `<span class="crop-name">${crop}</span>`;
        resultDiv.style.color = "#1b5e20"; // Ensure correct color
        
        // Display explanation and season if available
        if (result.explanation || result.season || result.details) {
            cropExplanation.textContent = result.explanation || result.details || 
                `Based on the environmental conditions, ${crop} is the most suitable crop for optimal yield.`;
            plantingSeason.textContent = result.season || 
                'Planting season varies by region. Consult local agricultural guidelines.';
            recommendationDetails.classList.remove('hidden');
        } else {
            // Show default message
            cropExplanation.textContent = `The AI model has analyzed all parameters and determined that ${crop} is the optimal crop for the given conditions.`;
            plantingSeason.textContent = 'Optimal planting time depends on local climate patterns.';
            recommendationDetails.classList.remove('hidden');
        }
        
        // Add animation
        resultDiv.style.transform = 'scale(1.1)';
        setTimeout(() => {
            resultDiv.style.transform = 'scale(1)';
        }, 300);
        
        console.log('Displayed result:', crop);
    }
    
    function showError(message) {
        resultDiv.innerHTML = `<span>${message}</span>`;
        resultDiv.style.color = "#f44336";
        recommendationDetails.classList.add('hidden');
        
        // Error animation
        resultDiv.style.transform = 'translateX(10px)';
        setTimeout(() => {
            resultDiv.style.transform = 'translateX(-10px)';
            setTimeout(() => {
                resultDiv.style.transform = 'translateX(0)';
            }, 100);
        }, 100);
    }
    
    // ===============================
    // LOCAL SIMULATION (FALLBACK)
    // ===============================
    
    function useLocalSimulation() {
        console.log('Using local simulation as fallback');
        
        resultDiv.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Running simulation...';
        
        setTimeout(() => {
            try {
                // Get values from form
                const temp = parseFloat(document.getElementById('Temperature_C').value) || 25;
                const rainfall = parseFloat(document.getElementById('Rainfall_mm').value) || 100;
                const soilPh = parseFloat(document.getElementById('Soil_pH').value) || 6.5;
                const moisture = parseFloat(document.getElementById('Soil_Moisture_%').value) || 50;
                const sunshine = parseFloat(document.getElementById('Sunshine_Hours').value) || 8;
                const ndvi = parseFloat(document.getElementById('NDVI').value) || 0.7;
                
                let crop, explanation, season;
                
                // Enhanced simulation logic
                if (temp > 30 && rainfall > 150 && ndvi > 0.7) {
                    crop = "Rice";
                    explanation = "Rice thrives in high temperatures (above 30°C) with abundant rainfall (>150mm) and high vegetation index (NDVI > 0.7).";
                    season = "Monsoon season (June to September)";
                } else if (soilPh < 6.5 && temp >= 15 && temp <= 25) {
                    crop = "Potato";
                    explanation = "Potatoes prefer slightly acidic soils (pH 5.0-6.5) and cool to moderate temperatures (15-25°C).";
                    season = "Winter season (October to February)";
                } else if (sunshine > 8 && moisture >= 40 && moisture <= 60) {
                    crop = "Wheat";
                    explanation = "Wheat grows well in sunny conditions (>8 hours) with moderate soil moisture (40-60%).";
                    season = "Rabi season (October to March)";
                } else if (temp > 25 && rainfall < 100 && sunshine > 9) {
                    crop = "Cotton";
                    explanation = "Cotton needs warm temperatures (>25°C), moderate rainfall (<100mm), and plenty of sunshine.";
                    season = "Summer (April to July)";
                } else if (ndvi > 0.6 && moisture > 60 && temp >= 20 && temp <= 30) {
                    crop = "Sugarcane";
                    explanation = "Sugarcane requires high vegetation density, abundant moisture, and warm temperatures.";
                    season = "Year-round in tropical regions";
                } else if (soilPh >= 6.0 && soilPh <= 7.5 && temp >= 20 && temp <= 30) {
                    crop = "Maize";
                    explanation = "Maize grows well in neutral soils (pH 6.0-7.5) with temperatures between 20-30°C.";
                    season = "Spring season (March to May)";
                } else {
                    crop = "Mixed Cropping";
                    explanation = "Based on the diverse conditions, consider mixed cropping or consult local agricultural experts.";
                    season = "Varies by crop selection";
                }
                
                displayResult({
                    crop: crop,
                    explanation: explanation,
                    season: season
                });
                
            } catch (simError) {
                console.error('Simulation error:', simError);
                showError('Simulation failed. Please check your input values.');
            }
        }, 1500);
    }
    
    // ===============================
    // DEMO DATA BUTTON
    // ===============================
    
    function addDemoButton() {
        const formActions = document.querySelector('.form-actions');
        
        // Remove existing demo button if present
        const existingDemoBtn = document.querySelector('.demo-btn');
        if (existingDemoBtn) {
            existingDemoBtn.remove();
        }
        
        const demoBtn = document.createElement('button');
        demoBtn.type = 'button';
        demoBtn.className = 'demo-btn';
        demoBtn.innerHTML = '<i class="fas fa-vial"></i> Try Demo Data';
        
        // Style the demo button to match the theme
        demoBtn.style.cssText = `
            background: linear-gradient(to right, #ff9800, #ffb74d);
            color: white;
            border: none;
            border-radius: 10px;
            padding: 15px 20px;
            font-size: 1rem;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 10px;
            margin-top: 10px;
            width: 100%;
        `;
        
        demoBtn.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-2px)';
            this.style.boxShadow = '0 5px 10px rgba(255, 152, 0, 0.3)';
        });
        
        demoBtn.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
            this.style.boxShadow = 'none';
        });
        
        demoBtn.addEventListener('click', function() {
            // Fill sample data
            const sampleData = {
                'Land_Surface_Temp_C': 28.5,
                'NDVI': 0.72,
                'Soil_Moisture_%': 52.3,
                'Rainfall_mm': 135.8,
                'Evapotranspiration_mm': 4.8,
                'Min_Temp_C': 18.2,
                'Max_Temp_C': 34.7,
                'Wind_Speed_kmph': 14.5,
                'Humidity_%': 68.9,
                'Temperature_C': 26.5,
                'Soil_pH': 6.8,
                'Sunshine_Hours': 9.2
            };
            
            // Populate form fields
            Object.keys(sampleData).forEach(key => {
                const input = document.getElementById(key);
                if (input) {
                    input.value = sampleData[key];
                    // Trigger validation styling
                    input.classList.add('valid');
                }
            });
            
            // Show feedback
            const originalText = demoBtn.innerHTML;
            demoBtn.innerHTML = '<i class="fas fa-check"></i> Demo Data Loaded!';
            demoBtn.style.background = 'linear-gradient(to right, #4caf50, #8bc34a)';
            
            setTimeout(() => {
                demoBtn.innerHTML = originalText;
                demoBtn.style.background = 'linear-gradient(to right, #ff9800, #ffb74d)';
                
                // Auto-submit after 500ms
                setTimeout(() => {
                    form.dispatchEvent(new Event('submit'));
                }, 500);
            }, 1500);
        });
        
        formActions.appendChild(demoBtn);
    }
    
    // ===============================
    // INITIALIZATION
    // ===============================
    
    // Add demo button
    addDemoButton();
    
    // Add keyboard shortcut for form submission (Ctrl+Enter)
    document.addEventListener('keydown', function(e) {
        if (e.ctrlKey && e.key === 'Enter') {
            form.dispatchEvent(new Event('submit'));
        }
    });
    
    console.log('Script loaded successfully');
});