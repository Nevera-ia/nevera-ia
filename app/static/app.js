
const form = document.querySelector('#form');
const input = document.querySelector('#message');
const imageInput = document.querySelector('#image-input');
const attachImageButton = document.querySelector('#attach-image');
const imagePreview = document.querySelector('#image-preview');
const previewImage = document.querySelector('#preview-image');
const removeImageButton = document.querySelector('#remove-image');

let selectedImage = null;
let imagePreviewUrl = null;
attachImageButton.addEventListener('click', () => {
    imageInput.click();
});

imageInput.addEventListener('change', () => {
    const file = imageInput.files[0];

    if (!file) return;

    const allowedTypes = [
        'image/jpeg',
        'image/png',
        'image/webp'
    ];

    if (!allowedTypes.includes(file.type)) {
        alert('Format non accepté. Utilisez PNG, JPEG ou WebP.');
        imageInput.value = '';
        return;
    }

    if (file.size > 10 * 1024 * 1024) {
        alert('L’image ne doit pas dépasser 10 Mo.');
        imageInput.value = '';
        return;
    }

    if (imagePreviewUrl) {
        URL.revokeObjectURL(imagePreviewUrl);
    }

    selectedImage = file;
    imagePreviewUrl = URL.createObjectURL(file);

    previewImage.src = imagePreviewUrl;
    imagePreview.hidden = false;
});

removeImageButton.addEventListener('click', () => {
    selectedImage = null;
    imageInput.value = '';

    if (imagePreviewUrl) {
        URL.revokeObjectURL(imagePreviewUrl);
        imagePreviewUrl = null;
    }

    previewImage.removeAttribute('src');
    imagePreview.hidden = true;
});
const chat = document.querySelector('#chat');
const intro = document.querySelector('#intro');
const provider = document.querySelector('#provider');
const conversationList = document.querySelector('#conversation-list');
const newChatButton = document.querySelector('#new-chat');
const memoryPanel = document.querySelector('#memory-panel');
const memoryList = document.querySelector('#memory-list');
const memoryStatus = document.querySelector('#memory-status');
const openMemoryButton = document.querySelector('#open-memory');
const closeMemoryButton = document.querySelector('#close-memory');
const consentOverlay = document.querySelector('#consent-overlay');
const consentAcceptButton = document.querySelector('#consent-accept');
const consentRefuseButton = document.querySelector('#consent-refuse');
const changeMemoryConsentButton = document.querySelector('#change-memory-consent');
const STORAGE_KEY = 'nevera_conversations_v1';
const ACTIVE_KEY = 'nevera_active_conversation_v1';
const OLD_STORAGE_KEY = 'nevera_current_conversation_v1';

let conversations = [];
let activeConversationId = null;
let isSending = false;
async function getSavedMemories() {
    const response = await fetch('/api/memory');

    if (!response.ok) {
        throw new Error('Impossible de récupérer les souvenirs.');
    }

    const data = await response.json();

    return Array.isArray(data.memories) ? data.memories : [];
}
async function getMemoryConsent() {
    const response = await fetch('/api/memory/consent');

    if (!response.ok) {
        throw new Error('Impossible de vérifier le consentement.');
    }

    const data = await response.json();
    return data.status;
}

async function setMemoryConsent(status) {
    const response = await fetch('/api/memory/consent', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ status })
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.detail || 'Impossible d’enregistrer le choix.');
    }

    return data.status;
}

async function initializeMemoryConsent() {
    try {
        const status = await getMemoryConsent();

        if (status === 'pending') {
            consentOverlay.hidden = false;
        }
    } catch (error) {
        console.error(error);
    }
}
changeMemoryConsentButton.addEventListener('click', async () => {
    try {
        const status = await getMemoryConsent();

        const choice = confirm(
            status === 'enabled'
                ? 'La mémoire est actuellement autorisà©e. Voulez-vous la désactiver ?'
                : 'La mémoire est actuellement dà©sactivée. Voulez-vous l’autoriser ?'
        );

        if (!choice) return;

        const newStatus = status === 'enabled' ? 'disabled' : 'enabled';

        await setMemoryConsent(newStatus);

        alert(
            newStatus === 'enabled'
                ? 'La mémoire est maintenant activée.'
                : 'La mémoire est maintenant dà©sactivée.'
        );

        await loadMemories();

    } catch (error) {
        alert(error.message);
    }
});
consentAcceptButton.addEventListener('click', async () => {
    try {
        await setMemoryConsent('enabled');
        consentOverlay.hidden = true;
    } catch (error) {
        alert(error.message);
    }
});

consentRefuseButton.addEventListener('click', async () => {
    try {
        await setMemoryConsent('disabled');
        consentOverlay.hidden = true;
    } catch (error) {
        alert(error.message);
    }
});
function createId() {
    return Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
}

function getActiveConversation() {
    return conversations.find(item => item.id === activeConversationId);
}

function saveConversations() {
    try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(conversations));
        localStorage.setItem(ACTIVE_KEY, activeConversationId || '');
    } catch (error) {
        console.error('Erreur de sauvegarde :', error);
    }
}

function migrateOldConversation() {
    try {
        const oldData = localStorage.getItem(OLD_STORAGE_KEY);

        if (!oldData) return;

        const oldMessages = JSON.parse(oldData);

        if (!Array.isArray(oldMessages) || oldMessages.length === 0) return;

        const messages = oldMessages.filter(message =>
            message &&
            ['user', 'assistant'].includes(message.role) &&
            typeof message.content === 'string'
        );

        if (messages.length === 0) return;

        conversations.push({
            id: createId(),
            title: getTitle(messages),
            messages,
            updatedAt: Date.now()
        });

        localStorage.removeItem(OLD_STORAGE_KEY);
    } catch (error) {
        console.error('Migration de l’ancienne conversation impossible :', error);
    }
}

function getTitle(messages) {
    const firstMessage = messages.find(message => message.role === 'user');

    if (!firstMessage) return 'Nouvelle discussion';

    const title = firstMessage.content.trim();

    return title.length > 32
        ? title.slice(0, 32) + '…'
        : title;
}

function addBubble(role, content, meta = '') {
    const bubble = document.createElement('div');
    bubble.className = `bubble ${role}`;
    bubble.textContent = content;

    if (meta) {
        const label = document.createElement('div');
        label.className = 'meta';
        label.textContent = meta;
        bubble.append(label);
    }

    chat.append(bubble);

    bubble.scrollIntoView({
        behavior: 'smooth',
        block: 'end'
    });

    return bubble;
}

function renderConversationList() {
    conversationList.innerHTML = '';

    const sorted = [...conversations].sort(
        (a, b) => b.updatedAt - a.updatedAt
    );

    sorted.forEach(conversation => {
        const item = document.createElement('div');
        item.className = 'conversation-item';

        if (conversation.id === activeConversationId) {
            item.classList.add('active');
        }

        const title = document.createElement('span');
        title.textContent = conversation.title || 'Nouvelle discussion';
        title.title = title.textContent;

        const actions = document.createElement('div');
        actions.className = 'conversation-actions';

        const renameButton = document.createElement('button');
        renameButton.type = 'button';
        renameButton.textContent = '✎';
        renameButton.title = 'Renommer';

        renameButton.addEventListener('click', event => {
            event.stopPropagation();

            const newTitle = prompt(
                'Nouveau nom de la discussion :',
                conversation.title
            );

            if (newTitle && newTitle.trim()) {
                conversation.title = newTitle.trim().slice(0, 60);
                saveConversations();
                renderConversationList();
            }
        });

        const deleteButton = document.createElement('button');
        deleteButton.type = 'button';
        deleteButton.textContent = 'à—';
        deleteButton.title = 'Supprimer';

        deleteButton.addEventListener('click', event => {
            event.stopPropagation();

            if (!confirm('Supprimer cette discussion ?')) return;

            conversations = conversations.filter(
                item => item.id !== conversation.id
            );

            if (activeConversationId === conversation.id) {
                activeConversationId = null;
                startNewConversation();
            } else {
                saveConversations();
                renderConversationList();
            }
        });

        actions.append(renameButton, deleteButton);
        item.append(title, actions);

        item.addEventListener('click', () => {
            openConversation(conversation.id);
        });

        conversationList.append(item);
    });
}

function renderMessages() {
    chat.innerHTML = '';

    const conversation = getActiveConversation();

    if (!conversation || conversation.messages.length === 0) {
        intro.hidden = false;
        return;
    }

    intro.hidden = true;

    conversation.messages.forEach(message => {
        addBubble(
            message.role,
            message.content,
            ''
        );
    });
}

function openConversation(id) {
    activeConversationId = id;
    saveConversations();
    renderConversationList();
    renderMessages();
}

function startNewConversation() {
    activeConversationId = null;

    chat.replaceChildren();

    intro.hidden = false;
    intro.style.display = 'block';

    input.value = '';

    saveConversations();
    renderConversationList();

    window.scrollTo({
        top: 0,
        behavior: 'smooth'
    });

    input.focus();
}

function ensureConversation() {
    let conversation = getActiveConversation();

    if (!conversation) {
        conversation = {
            id: createId(),
            title: 'Nouvelle discussion',
            messages: [],
            updatedAt: Date.now()
        };

        conversations.push(conversation);
        activeConversationId = conversation.id;
    }

    return conversation;
}

function detectMemoryRequest(text) {
    const explicitMatch = text.match(
        /^(?:nevera[,\s]*)?(?:retiens|mémorise|souviens-toi)\s+(?:que\s+)?(.+)$/i
    );

    if (explicitMatch) {
        return explicitMatch[1].trim();
    }

    return null;
}
async function saveMemory(content) {
    const response = await fetch('/api/memory', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ content })
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.detail || "Impossible d'enregistrer le souvenir");
    }

    return data;
}
openMemoryButton.addEventListener('click', async () => {
    memoryPanel.hidden = false;
    await loadMemories();
});

closeMemoryButton.addEventListener('click', () => {
    memoryPanel.hidden = true;
});
async function loadMemories() {
    memoryList.innerHTML = '<p>Chargement...</p>';
memoryStatus.textContent = 'Vérification du statut...';

try {
    const consentResponse = await fetch('/api/memory/consent');
    const consentData = await consentResponse.json();

    if (consentData.status === 'enabled') {
        memoryStatus.textContent = 'mémoire activée — Nevera peut utiliser tes souvenirs.';
    } else {
        memoryStatus.textContent = 'mémoire dà©sactivée — tes souvenirs restent conservés, mais ne sont pas utilisà©s.';
    }
} catch (error) {
    memoryStatus.textContent = 'Impossible de vérifier le statut de la mémoire.';
}
    try {
        const response = await fetch('/api/memory');
        const data = await response.json();

        memoryList.innerHTML = '';

        if (!data.memories || data.memories.length === 0) {
            memoryList.innerHTML = '<p class="memory-empty">Aucun souvenir enregistré pour le moment.</p>';
            return;
        }

        data.memories.forEach(memory => {
            const item = document.createElement('div');
            item.className = 'memory-item';

            const content = document.createElement('p');
            content.textContent = memory.content;
const edit = document.createElement('button');
edit.type = 'button';
edit.textContent = 'Modifier';

edit.addEventListener('click', async () => {
    const updatedContent = prompt(
        'Modifier ce souvenir :',
        memory.content
    );

    if (updatedContent === null) return;

    if (!updatedContent.trim()) {
        alert('Le souvenir ne peut pas être vide.');
        return;
    }

    try {
        const result = await fetch(`/api/memory/${memory.id}`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                content: updatedContent
            })
        });

        const data = await result.json();

        if (!result.ok) {
            alert(data.detail || 'Impossible de modifier ce souvenir.');
            return;
        }

        await loadMemories();

    } catch (error) {
        alert('Erreur lors de la modification.');
    }
});

            const remove = document.createElement('button');
            remove.type = 'button';
            remove.textContent = 'Supprimer';

            remove.addEventListener('click', async () => {
                if (!confirm('Supprimer ce souvenir ?')) return;

                const result = await fetch(`/api/memory/${memory.id}`, {
                    method: 'DELETE'
                });

                if (result.ok) {
                    loadMemories();
                }
            });

            item.append(content, edit, remove);
            memoryList.append(item);
        });

    } catch (error) {
        memoryList.innerHTML = '<p>Impossible de charger les souvenirs.</p>';
    }
}
async function sendMessage(text) {
    const cleanText = text.trim();
    const hasImage = Boolean(selectedImage);

    if ((!cleanText && !hasImage) || isSending) return;

    const imageToSend = selectedImage;
    const messageContent = cleanText || "Analyse l'image jointe en détail.";

    isSending = true;
    input.value = '';
    intro.hidden = true;

    const conversation = ensureConversation();

    conversation.messages.push({
        role: 'user',
        content: hasImage
            ? `${messageContent}\n[Image jointe]`
            : cleanText
    });

    conversation.title = getTitle(conversation.messages);
    conversation.updatedAt = Date.now();

    addBubble(
        'user',
        hasImage ? `📷 Image jointe\n${messageContent}` : cleanText
    );

    saveConversations();
    renderConversationList();

    const waiting = addBubble('assistant', 'Nevera prépare une réponse…');
   
    try {
    if (imageToSend) {
    const formData = new FormData();

    formData.append('image', imageToSend);
    formData.append('prompt', messageContent);

    const response = await fetch('/api/analyze-image', {
        method: 'POST',
        body: formData
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.detail || "Échec de l'analyse de l'image.");
    }

    const answer = data.analysis || "Aucune analyse reçue.";

    waiting.textContent = answer;


    conversation.messages.push({
        role: 'assistant',
        content: answer
    });

    conversation.updatedAt = Date.now();
    saveConversations();
    renderConversationList();

    selectedImage = null;
    imageInput.value = '';

    if (imagePreviewUrl) {
        URL.revokeObjectURL(imagePreviewUrl);
        imagePreviewUrl = null;
    }

    previewImage.removeAttribute('src');
    imagePreview.hidden = true;

    return;
}    
    const memoryContent = detectMemoryRequest(cleanText);

        if (memoryContent) {
            const savedMemories = await getSavedMemories();

            const normalizeMemory = value =>
                value.normalize('NFD')
                    .replace(/[\u0300-\u036f]/g, '')
                    .replace(/\s+/g, ' ')
                    .trim()
                    .toLowerCase();

            const alreadyExists = savedMemories.some(memory =>
                normalizeMemory(memory.content) === normalizeMemory(memoryContent)
            );

            if (alreadyExists) {
                waiting.textContent = "Ce souvenir existe dà©jà  dans ma mémoire.";
            } else {
                const accepted = confirm(
                    `Nevera souhaite enregistrer ce souvenir :\n\n"${memoryContent}"\n\nConfirmer l'enregistrement ?`
                );

                if (accepted) {
                    const result = await saveMemory(memoryContent);

                    waiting.textContent = result.status === "already_exists"
                        ? "Ce souvenir existe dà©jà  dans ma mémoire."
                        : "C'est enregistré. Je pourrai utiliser ce souvenir lors de prochaines conversations.";
                } else {
                    waiting.textContent = "D'accord, je n'ai pas enregistré ce souvenir.";
                }
            }

          

            conversation.messages.push({
                role: 'assistant',
                content: waiting.textContent
            });

            conversation.updatedAt = Date.now();
            saveConversations();
            renderConversationList();

            const meta = document.createElement('div');
            meta.className = 'meta';
            
            waiting.append(meta);

            return;
        }

        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                messages: conversation.messages.slice(-20),
                provider: 'auto'
            })
        });

        if (!response.ok) {
            const errorText = await response.text();
            throw new Error(errorText || 'Erreur du serveur');
        }

        if (!response.body) {
            throw new Error('Le streaming n’est pas disponible');
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder('utf-8');

        let answer = '';

        while (true) {
            const { value, done } = await reader.read();

            if (done) break;

            answer += decoder.decode(value, { stream: true });
            waiting.textContent = answer;
        }

        answer += decoder.decode();
        waiting.textContent = answer;

        const meta = document.createElement('div');
        meta.className = 'meta';
        
        waiting.append(meta);

        conversation.messages.push({
            role: 'assistant',
            content: answer
        });

        conversation.updatedAt = Date.now();
        saveConversations();
        renderConversationList();

    } catch (error) {
        waiting.textContent =
            `Impossible d'obtenir une réponse : ${error.message}`;

        conversation.messages.pop();
        saveConversations();

    } finally {
        isSending = false;
        input.focus();
    }
}

form.addEventListener('submit', event => {
    event.preventDefault();
    sendMessage(input.value);
});

document.querySelectorAll('[data-prompt]').forEach(button => {
    button.addEventListener('click', () => {
        sendMessage(button.dataset.prompt);
    });
});

newChatButton.addEventListener('click', startNewConversation);

// Chargement des discussions sauvegardées
try {
    const saved = localStorage.getItem(STORAGE_KEY);

    if (saved) {
        const parsed = JSON.parse(saved);

        if (Array.isArray(parsed)) {
            conversations = parsed.filter(conversation =>
                conversation &&
                typeof conversation.id === 'string' &&
                Array.isArray(conversation.messages)
            );
        }
    }

    migrateOldConversation();

    // Toujours crà©er une nouvelle discussion à  l'ouverture du site
    startNewConversation();

} catch (error) {
    console.error('Erreur au chargement de Nevera :', error);
    startNewConversation();
}

initializeMemoryConsent();
initializeMemoryConsent();

