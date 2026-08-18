FROM node:20-alpine

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .

EXPOSE 5173

# docker-compose.yml bind-mounts the host frontend/ directory over /app for
# live-reload local dev, which would shadow a production build's dist/ --
# so this container runs the Vite dev server, not a build+preview. Use a
# separate `docker build` + static server (or frontend/npm run build) for a
# production image later; that's out of scope for this pass.
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"]
