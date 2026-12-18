document.addEventListener('DOMContentLoaded', () => {

    console.log(' JS del Instituto Cumbres de Cóndores Poniente (ICCP) inicializado.');

    const header = document.querySelector('header');
    const sections = document.querySelectorAll('section');
    const navLinks = document.querySelectorAll('nav ul li a');

    window.addEventListener('scroll', () => {
        if (window.scrollY > 50) {
            header.style.boxShadow = '0 10px 25px rgba(0,0,0,0.08)';
        } else {
            header.style.boxShadow = '0 4px 20px rgba(0,0,0,0.03)';
        }

        let currentSection = '';
        sections.forEach(section => {
            const sectionTop = section.offsetTop - 140;
            const sectionHeight = section.clientHeight;
            if (window.scrollY >= sectionTop && window.scrollY < sectionTop + sectionHeight) {
                currentSection = section.getAttribute('id');
            }
        });

        navLinks.forEach(link => {
            link.classList.remove('active');
            if (link.getAttribute('href') === `#${currentSection}`) {
                link.classList.add('active');
            }
        });
    });

   document.querySelectorAll('.card-link').forEach(link => {
    link.addEventListener('click', function(event) {
        const destino = this.getAttribute('href');

        // Los enlaces con destino real funcionan normalmente.
        if (destino && destino !== '#') {
            return;
        }

        // Mantener el aviso solo para enlaces sin configurar.
        event.preventDefault();

        const titulo = this.closest('.access-card')?.querySelector('h3')?.textContent || 'Servicio';

        alert(`Accediendo al portal de: ${titulo}. Serás redirigido a la plataforma institucional ICCP.`);
    });
});

const contactForm = document.querySelector('.contact-form');

if (contactForm) {
    let enviando = false;

    contactForm.addEventListener('submit', async (e) => {
        e.preventDefault();

        if (enviando) return;

        const datos = {
            nombre: contactForm.elements.nombre.value.trim(),
            email: contactForm.elements.email.value.trim(),
            asunto: contactForm.elements.asunto.value.trim(),
            mensaje: contactForm.elements.mensaje.value.trim()
        };

        if (Object.values(datos).some(valor => !valor)) {
            alert('Por favor, completa todos los campos.');
            return;
        }

        const boton = contactForm.querySelector('button[type="submit"]');
        const textoOriginal = boton ? boton.textContent : '';

        enviando = true;

        if (boton) {
            boton.disabled = true;
            boton.textContent = 'Enviando...';
        }

        try {
            const respuesta = await fetch('/api/contacto', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(datos)
            });

            const resultado = await respuesta.json();

            if (!respuesta.ok) {
                throw new Error(
                    resultado.mensaje || 'No fue posible registrar la consulta.'
                );
            }

            alert(
                '¡Consulta registrada correctamente!\n\n' +
                'Gracias por comunicarte con el Instituto Cumbres de ' +
                'Cóndores Poniente.\n\n' +
                'Para obtener más información, puedes acudir ' +
                'presencialmente al establecimiento. Los días y horarios ' +
                'de atención serán informados próximamente.'
            );

            contactForm.reset();

        } catch (error) {
            alert(
                error.message ||
                'Ocurrió un problema al enviar la consulta.'
            );

        } finally {
            enviando = false;

            if (boton) {
                boton.disabled = false;
                boton.textContent = textoOriginal;
            }
        }
    });
}

    const backToTopBtn = document.createElement('button');
    backToTopBtn.innerHTML = '↑';
    backToTopBtn.id = 'backToTop';
    document.body.appendChild(backToTopBtn);

    Object.assign(backToTopBtn.style, {
        position: 'fixed',
        bottom: '30px',
        right: '30px',
        width: '45px',
        height: '45px',
        borderRadius: '50%',
        backgroundColor: '#E61F26',
        color: '#FFFFFF',
        border: 'none',
        fontSize: '20px',
        fontWeight: 'bold',
        cursor: 'pointer',
        display: 'none',
        zIndex: '999',
        boxShadow: '0 4px 12px rgba(230, 31, 38, 0.4)',
        transition: 'transform 0.3s, opacity 0.3s'
    });

    window.addEventListener('scroll', () => {
        if (window.scrollY > 400) {
            backToTopBtn.style.display = 'block';
            backToTopBtn.style.opacity = '1';
        } else {
            backToTopBtn.style.opacity = '0';
            setTimeout(() => {
                if (window.scrollY <= 400) backToTopBtn.style.display = 'none';
            }, 300);
        }
    });

    backToTopBtn.addEventListener('click', () => {
        window.scrollTo({
            top: 0,
            behavior: 'smooth'
        });
    });

});


// NOTICIAS DINÁMICAS DEL ICCP

document.addEventListener('DOMContentLoaded', () => {

    const contenedorNoticias = document.querySelector('.news-grid');

    if (!contenedorNoticias) return;

    async function cargarNoticias() {

        try {
            const respuesta = await fetch('/api/noticias');

            if (!respuesta.ok) {
                throw new Error('No fue posible cargar las noticias.');
            }

            const resultado = await respuesta.json();

            if (!resultado.ok) {
                throw new Error('El servidor no pudo obtener las noticias.');
            }

            contenedorNoticias.innerHTML = '';

            if (!resultado.noticias.length) {

                const aviso = document.createElement('p');

                aviso.textContent =
                    'Actualmente no hay noticias institucionales disponibles.';

                contenedorNoticias.appendChild(aviso);

                return;
            }

            resultado.noticias.forEach(noticia => {

                const tarjeta = document.createElement('article');
                tarjeta.className = 'news-card';

                const informacion = document.createElement('div');
                informacion.className = 'news-info';

                const categoria = document.createElement('span');
                categoria.className = 'news-date';
                categoria.textContent = noticia.categoria || 'Institucional';

                const titulo = document.createElement('h3');
                titulo.textContent = noticia.titulo;

                const resumen = document.createElement('p');
                resumen.textContent = noticia.resumen || '';

                informacion.appendChild(categoria);
                informacion.appendChild(titulo);
                informacion.appendChild(resumen);

                if (noticia.imagen_url) {

                    const imagenContenedor = document.createElement('div');
                    imagenContenedor.className = 'news-img-box';

                    const imagen = document.createElement('img');

                    imagen.src = noticia.imagen_url;
                    imagen.alt = noticia.titulo;
                    imagen.loading = 'lazy';

                    imagenContenedor.appendChild(imagen);
                    tarjeta.appendChild(imagenContenedor);
                }

                tarjeta.appendChild(informacion);
                contenedorNoticias.appendChild(tarjeta);

            });

        } catch (error) {

            console.error('Error al cargar noticias:', error);

            contenedorNoticias.textContent =
                'No fue posible cargar las noticias en este momento.';
        }
    }

    cargarNoticias();

});